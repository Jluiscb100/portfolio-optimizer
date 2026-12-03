# The answer in two sentences (H37): every form, current and proposed

Built on 3 Dec: the recommended texts (the proposed text where none is recommended; forms marked unchanged are unchanged).

The answer above the results is one sentence today. The proposal splits it in two: first the method that earned the most above cash for the risk it took, then the steadiest mix. This document lists every form the answer can take in the code, each with its current text and the proposed text. Nothing is built yet: the templates change only after your approval.

## How the texts were made

Every text below was printed by code, not typed: the current one by the app's own function, the proposed one by the same function with the proposed templates swapped in, so the branching, the figures and their rounding are exactly the app's. Each case states its assets, dates, risk-free rate, max weight and ticked methods, so it can be reproduced.

- **Prices.** The saved prices file of the ready-made example (`data/snapshots/preset_prices.csv`, last date 27 Nov 2026), with the sample covariance. The cases use its ten stocks, or a few of them over a shorter window, found by searching that file for a case of each form. In the app the example on "5 years" reads that same file (cases A1 to A4, D1, D4, F1 to F3); any other selection downloads fresh prices from Yahoo Finance, so its figures can differ slightly from the ones here.
- **Risk-free rate.** As the slider holds it: 4.15% (the saved T-bill rate) or, where a case needs a high rate to occur, 10.00% (the top of the slider). The rate is now shown with two decimals, like the slider (H19, already built).
- **Methods without a result.** Cases A3, A4, D4, E4, F1 and F2 remove a method's result as if its solver had found no answer. That cannot be set from the screen, and it is the only way to show those forms; it is stated in each case. Every other "no result" (always Maximum Sharpe, when nothing beats cash) happens in the run itself.
- **Word counts.** Words are counted between spaces, so "21.8%" is one word. Counts are given per sentence, for example "25 + 11 words".

To reproduce a case with the package:

```python
import pandas as pd
from optimizer.data import SNAPSHOT_PATH
from optimizer.estimators import build_inputs
from optimizer.metrics import run_all
from optimizer.narrative import one_sentence_answer

prices = pd.read_csv(SNAPSHOT_PATH, index_col=0, parse_dates=True)
inputs = build_inputs(prices.loc["2022-11-28":"2023-11-27", ["JNJ", "XOM"]], 0.0415, 1.0)
print(one_sentence_answer(run_all(inputs), inputs))  # case B1, current text
```

## The proposal in short

1. **Best first, steadiest second.** The first sentence names the method that earned the most above cash for its risk (or says that none did), the second the steadiest mix.
2. **The figures follow a colon,** as in your model: "21.8% a year on average, with swings (volatility) of about 14.1%".
3. **"With hindsight" or "Looking back at ..." is said once,** at the start of the comparison, as today.
4. **"Swings (volatility)" at first use, then "swings".** This also fixes a gap in today's text: when three or more methods tie (A11 to A13), the answer never says that swings means volatility.
5. **About 25 words per sentence.** The main form meets it exactly (25 + 11). Where a longer opener pushes a sentence past 25 words, the recommended text takes one or two small steps, shown under "Recommended" in each case: the count of methods that could be computed becomes a short sentence of its own ("Of the 5 methods, 4 could be computed. Looking back, ..."), and if it is still long, the best's figures get a sentence of their own ("It averaged 21.8% a year, with swings (volatility) of about 14.1%."). Those forms then have three sentences.
6. **Forms with no comparison** (one method, a single asset, nothing computed) stay one sentence when they are 25 words or fewer, and split at their natural break when longer.
7. **No figure changes.** Across 27,776 answers (every case below, with every combination of methods failing and every selection of methods) the proposed text holds exactly the same figures as the current one. With the recommended steps, 278 of those answers (1%) still have a sentence over 25 words, at most 31, all of them a "Looking back at the N methods you selected" opener followed by three or four method names.

## Every form

The forms are grouped: A, a comparison with a best; B, nothing above cash; C, methods that land on one portfolio; D, a single method; E, a single asset; F, nothing to show.

### A1. The main form: all five methods

Case: the ten stocks of the ready-made example; 29 Nov 2021 to 27 Nov 2026; risk-free rate 4.15%; max weight 30%; sample covariance; methods ticked: all five.

Current (36 words):

> With hindsight, Maximum Sharpe earned the most above cash for the risk it took, averaging 21.8% a year with swings (volatility) of about 14.1%, while Minimum variance was the steadiest mix, with swings of about 12.2%.

Proposed (25 + 11 words):

> With hindsight, Maximum Sharpe earned the most above cash for the risk it took: 21.8% a year on average, with swings (volatility) of about 14.1%. Minimum variance was the steadiest mix, with swings of about 12.2%.

Templates in the code: `BEST`, `WITH_HINDSIGHT`, `WHILE_STEADIEST`.

### A2. Some methods ticked

Case: the ten stocks of the ready-made example; 29 Nov 2021 to 27 Nov 2026; risk-free rate 4.15%; max weight 30%; sample covariance; methods ticked: Equal weight, Maximum Sharpe, Inverse volatility.

Current (42 words):

> Looking back at the 3 methods you selected, Maximum Sharpe earned the most above cash for the risk it took, averaging 21.8% a year with swings (volatility) of about 14.1%, while Inverse volatility was the steadiest mix, with swings of about 12.9%.

Proposed (31 + 11 words):

> Looking back at the 3 methods you selected, Maximum Sharpe earned the most above cash for the risk it took: 21.8% a year on average, with swings (volatility) of about 14.1%. Inverse volatility was the steadiest mix, with swings of about 12.9%.

Recommended, to keep each sentence within 25 words (20 + 11 + 11 words):

> Looking back at the 3 methods you selected, Maximum Sharpe earned the most above cash for the risk it took. It averaged 21.8% a year, with swings (volatility) of about 14.1%. Inverse volatility was the steadiest mix, with swings of about 12.9%.

Templates in the code: `BEST`, `LOOKING_BACK_SELECTED`, `WHILE_STEADIEST`.

### A3. All five ticked, one without a result

Case: the ten stocks of the ready-made example; 29 Nov 2021 to 27 Nov 2026; risk-free rate 4.15%; max weight 30%; sample covariance; methods ticked: all five. Without a result, as if the solver had found no answer: Minimum variance.

Current (46 words):

> Looking back at the 5 methods, of which 4 could be computed, Maximum Sharpe earned the most above cash for the risk it took, averaging 21.8% a year with swings (volatility) of about 14.1%, while Risk parity was the steadiest mix, with swings of about 12.8%.

Proposed (35 + 11 words):

> Looking back at the 5 methods, of which 4 could be computed, Maximum Sharpe earned the most above cash for the risk it took: 21.8% a year on average, with swings (volatility) of about 14.1%. Risk parity was the steadiest mix, with swings of about 12.8%.

Recommended, to keep each sentence within 25 words (8 + 25 + 11 words):

> Of the 5 methods, 4 could be computed. Looking back, Maximum Sharpe earned the most above cash for the risk it took: 21.8% a year on average, with swings (volatility) of about 14.1%. Risk parity was the steadiest mix, with swings of about 12.8%.

Templates in the code: `BEST`, `LOOKING_BACK_COMPUTED`, `WHILE_STEADIEST`.

### A4. Some ticked, one of them without a result

Case: the ten stocks of the ready-made example; 29 Nov 2021 to 27 Nov 2026; risk-free rate 4.15%; max weight 30%; sample covariance; methods ticked: Equal weight, Minimum variance, Maximum Sharpe. Without a result, as if the solver had found no answer: Minimum variance.

Current (48 words):

> Looking back at the 3 methods you selected, of which 2 could be computed, Maximum Sharpe earned the most above cash for the risk it took, averaging 21.8% a year with swings (volatility) of about 14.1%, while Equal weight was the steadiest mix, with swings of about 13.3%.

Proposed (37 + 11 words):

> Looking back at the 3 methods you selected, of which 2 could be computed, Maximum Sharpe earned the most above cash for the risk it took: 21.8% a year on average, with swings (volatility) of about 14.1%. Equal weight was the steadiest mix, with swings of about 13.3%.

Recommended, to keep each sentence within 25 words (10 + 25 + 11 words):

> Of the 3 methods you selected, 2 could be computed. Looking back, Maximum Sharpe earned the most above cash for the risk it took: 21.8% a year on average, with swings (volatility) of about 14.1%. Equal weight was the steadiest mix, with swings of about 13.3%.

Templates in the code: `BEST`, `LOOKING_BACK_SELECTED_AND_COMPUTED`, `WHILE_STEADIEST`.

### A5. The best is a portfolio two methods share

Case: AAPL, MSFT, PG, UNH, WMT; 27 Nov 2023 to 26 Nov 2025; risk-free rate 10.00%; max weight 21%; sample covariance; methods ticked: all five.

Current (43 words):

> With hindsight, the portfolio shared by Maximum Sharpe and Inverse volatility earned the most above cash for the risk it took, averaging 14.9% a year with swings (volatility) of about 14.4%, while Minimum variance was the steadiest mix, with swings of about 14.3%.

Proposed (32 + 11 words):

> With hindsight, the portfolio shared by Maximum Sharpe and Inverse volatility earned the most above cash for the risk it took: 14.9% a year on average, with swings (volatility) of about 14.4%. Minimum variance was the steadiest mix, with swings of about 14.3%.

Recommended, to keep each sentence within 25 words (21 + 11 + 11 words):

> With hindsight, the portfolio shared by Maximum Sharpe and Inverse volatility earned the most above cash for the risk it took. It averaged 14.9% a year, with swings (volatility) of about 14.4%. Minimum variance was the steadiest mix, with swings of about 14.3%.

Templates in the code: `BEST`, `WITH_HINDSIGHT`, `SHARED_BY`, `WHILE_STEADIEST`.

### A6. The steadiest is a portfolio two methods share

Case: AAPL, HD, KO, PG; 27 Nov 2023 to 26 Nov 2025; risk-free rate 10.00%; max weight 26%; sample covariance; methods ticked: all five.

Current (45 words):

> With hindsight, Maximum Sharpe earned the most above cash for the risk it took, averaging 13.7% a year with swings (volatility) of about 14.0%, while the portfolio shared by Minimum variance, Risk parity and Inverse volatility was the steadiest mix, with swings of about 13.6%.

Proposed (25 + 20 words):

> With hindsight, Maximum Sharpe earned the most above cash for the risk it took: 13.7% a year on average, with swings (volatility) of about 14.0%. The portfolio shared by Minimum variance, Risk parity and Inverse volatility was the steadiest mix, with swings of about 13.6%.

Templates in the code: `BEST`, `WITH_HINDSIGHT`, `WHILE_STEADIEST`, `SHARED_BY`.

### A7. Two or more show the same lowest volatility

Case: HD, JNJ, JPM, MSFT, XOM; 27 Nov 2020 to 25 Nov 2022; risk-free rate 10.00%; max weight 30%; sample covariance; methods ticked: all five.

Current (41 words):

> With hindsight, Maximum Sharpe earned the most above cash for the risk it took, averaging 28.4% a year with swings (volatility) of about 16.5%, while Minimum variance, Risk parity and Inverse volatility were the steadiest mixes, with swings of about 16.0%.

Proposed (25 + 16 words):

> With hindsight, Maximum Sharpe earned the most above cash for the risk it took: 28.4% a year on average, with swings (volatility) of about 16.5%. Minimum variance, Risk parity and Inverse volatility were the steadiest mixes, with swings of about 16.0%.

Templates in the code: `BEST`, `WITH_HINDSIGHT`, `WHILE_STEADIEST`, `WERE`.

### A8. Two tied for the best

Case: AAPL, JNJ, KO; 27 Nov 2023 to 27 Nov 2026; risk-free rate 4.15%; max weight 45%; sample covariance; methods ticked: all five.

Current (44 words):

> With hindsight, Maximum Sharpe and Inverse volatility tied for the most above cash for the risk they took, averaging 23.6% and 23.5% a year with swings (volatility) of about 13.8% and 13.7%, while Minimum variance was the steadiest mix, with swings of about 13.6%.

Proposed (33 + 11 words):

> With hindsight, Maximum Sharpe and Inverse volatility tied for the most above cash for the risk they took: 23.6% and 23.5% a year on average, with swings (volatility) of about 13.8% and 13.7%. Minimum variance was the steadiest mix, with swings of about 13.6%.

Recommended, to keep each sentence within 25 words (18 + 15 + 11 words):

> With hindsight, Maximum Sharpe and Inverse volatility tied for the most above cash for the risk they took. They averaged 23.6% and 23.5% a year, with swings (volatility) of about 13.8% and 13.7%. Minimum variance was the steadiest mix, with swings of about 13.6%.

Templates in the code: `TWO_TIED`, `WITH_HINDSIGHT`, `WHILE_STEADIEST`.

### A9. Two tied for the best, one of them also the steadiest

Case: JPM, KO, MSFT; 27 Nov 2020 to 25 Nov 2022; risk-free rate 10.00%; max weight 60%; sample covariance; methods ticked: all five.

Current (45 words):

> With hindsight, Minimum variance and Maximum Sharpe tied for the most above cash for the risk they took, averaging 12.9% and 12.9% a year with swings (volatility) of about 16.6% and 16.7%, and Minimum variance was also the steadiest mix, with swings of about 16.6%.

Proposed (33 + 12 words):

> With hindsight, Minimum variance and Maximum Sharpe tied for the most above cash for the risk they took: 12.9% and 12.9% a year on average, with swings (volatility) of about 16.6% and 16.7%. Minimum variance was also the steadiest mix, with swings of about 16.6%.

Recommended, to keep each sentence within 25 words (18 + 15 + 12 words):

> With hindsight, Minimum variance and Maximum Sharpe tied for the most above cash for the risk they took. They averaged 12.9% and 12.9% a year, with swings (volatility) of about 16.6% and 16.7%. Minimum variance was also the steadiest mix, with swings of about 16.6%.

Templates in the code: `TWO_TIED`, `WITH_HINDSIGHT`, `ALSO_STEADIEST`.

### A10. Two tied for the best, both also the steadiest

Case: PG, UNH, XOM; 27 Nov 2023 to 27 Nov 2024; risk-free rate 4.15%; max weight 45%; sample covariance; methods ticked: all five.

Current (39 words):

> With hindsight, Minimum variance and Maximum Sharpe tied for the most above cash for the risk they took, averaging 18.6% and 18.7% a year with swings (volatility) of about 11.6% and 11.6%, and they were also the steadiest mixes.

Proposed (33 + 6 words):

> With hindsight, Minimum variance and Maximum Sharpe tied for the most above cash for the risk they took: 18.6% and 18.7% a year on average, with swings (volatility) of about 11.6% and 11.6%. They were also the steadiest mixes.

Recommended, to keep each sentence within 25 words (18 + 15 + 6 words):

> With hindsight, Minimum variance and Maximum Sharpe tied for the most above cash for the risk they took. They averaged 18.6% and 18.7% a year, with swings (volatility) of about 11.6% and 11.6%. They were also the steadiest mixes.

Templates in the code: `TWO_TIED`, `WITH_HINDSIGHT`, `BOTH_ALSO_STEADIEST`.

### A11. Three or more tied for the best

Case: AAPL, KO; 27 Nov 2024 to 26 Nov 2025; risk-free rate 10.00%; max weight 100%; sample covariance; methods ticked: all five.

Current (32 words):

> With hindsight, Maximum Sharpe, Risk parity and Inverse volatility tied for the most above cash for the risk they took, while Minimum variance was the steadiest mix, with swings of about 16.3%.

Proposed (20 + 12 words):

> With hindsight, Maximum Sharpe, Risk parity and Inverse volatility tied for the most above cash for the risk they took. Minimum variance was the steadiest mix, with swings (volatility) of about 16.3%.

Templates in the code: `SEVERAL_TIED`, `WITH_HINDSIGHT`, `WHILE_STEADIEST`.

### A12. Three or more tied, some of them also the steadiest

Case: HD, JPM, PG, WMT; 27 Nov 2018 to 27 Nov 2023; risk-free rate 4.15%; max weight 26%; sample covariance; methods ticked: all five.

Current (42 words):

> With hindsight, Equal weight, Minimum variance, Maximum Sharpe, Risk parity and Inverse volatility tied for the most above cash for the risk they took, and Minimum variance, Maximum Sharpe and Inverse volatility were also the steadiest mixes, with swings of about 19.8%.

Proposed (24 + 18 words):

> With hindsight, Equal weight, Minimum variance, Maximum Sharpe, Risk parity and Inverse volatility tied for the most above cash for the risk they took. Minimum variance, Maximum Sharpe and Inverse volatility were also the steadiest mixes, with swings (volatility) of about 19.8%.

Templates in the code: `SEVERAL_TIED`, `WITH_HINDSIGHT`, `ALSO_STEADIEST`, `WERE`.

### A13. Three or more tied, all of them also the steadiest

Case: AAPL, HD, JNJ, KO, UNH; 27 Nov 2023 to 27 Nov 2026; risk-free rate 4.15%; max weight 21%; sample covariance; methods ticked: all five.

Current (34 words):

> With hindsight, Minimum variance, Maximum Sharpe, Risk parity and Inverse volatility tied for the most above cash for the risk they took, and they were also the steadiest mixes, with swings of about 13.9%.

Proposed (22 + 12 words):

> With hindsight, Minimum variance, Maximum Sharpe, Risk parity and Inverse volatility tied for the most above cash for the risk they took. They were also the steadiest mixes, with swings (volatility) of about 13.9%.

Templates in the code: `SEVERAL_TIED`, `WITH_HINDSIGHT`, `ALSO_STEADIEST`, `THEY`, `WERE`.

### A14. One method is both

Case: HD, JNJ, JPM, MSFT, XOM; 27 Nov 2020 to 25 Nov 2022; risk-free rate 10.00%; max weight 30%; sample covariance; methods ticked: Equal weight, Minimum variance.

Current (36 words):

> Looking back at the 2 methods you selected, Minimum variance both earned the most above cash for the risk it took and was the steadiest mix, averaging 22.4% a year with swings (volatility) of about 16.0%.

Proposed (31 + 6 words):

> Looking back at the 2 methods you selected, Minimum variance earned the most above cash for the risk it took: 22.4% a year on average, with swings (volatility) of about 16.0%. It was also the steadiest mix.

Recommended, to keep each sentence within 25 words (20 + 17 words):

> Looking back at the 2 methods you selected, Minimum variance earned the most above cash for the risk it took. It averaged 22.4% a year, with swings (volatility) of about 16.0%, and was also the steadiest mix.

Templates in the code: `ONE_METHOD_IS_BOTH`, `LOOKING_BACK_SELECTED`.

### A15. Several methods share the portfolio that is both, because of the cap

Case: JNJ, JPM, PG, UNH, WMT; 27 Nov 2024 to 26 Nov 2025; risk-free rate 4.15%; max weight 21%; sample covariance; methods ticked: all five.

Current (50 words):

> With hindsight, Minimum variance, Maximum Sharpe, Risk parity and Inverse volatility land on the same portfolio here, because the cap sets the weights; that portfolio earned the most above cash for the risk it took and was the steadiest mix, averaging 6.5% a year with swings (volatility) of about 15.2%.

Proposed (23 + 22 + 6 words):

> With hindsight, Minimum variance, Maximum Sharpe, Risk parity and Inverse volatility land on the same portfolio here, because the cap sets the weights. It earned the most above cash for the risk it took: 6.5% a year on average, with swings (volatility) of about 15.2%. It was also the steadiest mix.

Templates in the code: `SHARED_PORTFOLIO_IS_BOTH`, `WITH_HINDSIGHT`, `BECAUSE_OF_THE_CAP`.

### A16. Two methods share the portfolio that is both, not because of the cap

Case: HD, PG; 28 Nov 2022 to 27 Nov 2023; risk-free rate 4.15%; max weight 100%; sample covariance; methods ticked: Equal weight, Risk parity, Inverse volatility.

Current (46 words):

> Looking back at the 3 methods you selected, Risk parity and Inverse volatility land on the same portfolio here; that portfolio earned the most above cash for the risk it took and was the steadiest mix, averaging 5.1% a year with swings (volatility) of about 13.9%.

Proposed (19 + 22 + 6 words):

> Looking back at the 3 methods you selected, Risk parity and Inverse volatility land on the same portfolio here. It earned the most above cash for the risk it took: 5.1% a year on average, with swings (volatility) of about 13.9%. It was also the steadiest mix.

Templates in the code: `SHARED_PORTFOLIO_IS_BOTH`, `LOOKING_BACK_SELECTED`.

### B1. No allowed mix beat cash

Case: JNJ, XOM; 28 Nov 2022 to 27 Nov 2023; risk-free rate 4.15%; max weight 100%; sample covariance; methods ticked: all five. No result in the run itself: Maximum Sharpe.

Current (39 words):

> No mix of these assets within the limits averaged more than cash (4.15% a year), so there is no best trade-off to show; with hindsight, the steadiest mix was Minimum variance, with swings (volatility) of about 14.6% a year.

Proposed (23 + 16 words):

> No mix of these assets within the limits averaged more than cash (4.15% a year), so there is no best trade-off to show. With hindsight, the steadiest mix was Minimum variance, with swings (volatility) of about 14.6% a year.

Templates in the code: `NOTHING_BEATS_CASH`, `WITH_HINDSIGHT`.

### B2. No allowed mix beat cash, some ticked

Case: HD, JPM, PG; 29 Nov 2021 to 25 Nov 2022; risk-free rate 10.00%; max weight 35%; sample covariance; methods ticked: Minimum variance, Maximum Sharpe, Risk parity. No result in the run itself: Maximum Sharpe.

Current (54 words):

> No mix of these assets within the limits averaged more than cash (10.00% a year), so there is no best trade-off to show; looking back at the 3 methods you selected, of which 2 could be computed, the steadiest mixes were Minimum variance and Risk parity, with swings (volatility) of about 22.0% a year.

Proposed (23 + 31 words):

> No mix of these assets within the limits averaged more than cash (10.00% a year), so there is no best trade-off to show. Looking back at the 3 methods you selected, of which 2 could be computed, the steadiest mixes were Minimum variance and Risk parity, with swings (volatility) of about 22.0% a year.

Recommended, to keep each sentence within 25 words (23 + 10 + 19 words):

> No mix of these assets within the limits averaged more than cash (10.00% a year), so there is no best trade-off to show. Of the 3 methods you selected, 2 could be computed. Looking back, the steadiest mixes were Minimum variance and Risk parity, with swings (volatility) of about 22.0% a year.

Templates in the code: `NOTHING_BEATS_CASH`, `LOOKING_BACK_SELECTED_AND_COMPUTED`, `WERE`.

### B3. The ticked methods did not beat cash, a better mix exists

Case: JNJ, JPM, PG, WMT; 28 Nov 2022 to 27 Nov 2023; risk-free rate 10.00%; max weight 35%; sample covariance; methods ticked: Equal weight, Minimum variance.

Current (33 words):

> Looking back at the 2 methods you selected, Minimum variance was the steadiest mix, with swings (volatility) of about 11.0% a year, and none of them averaged more than cash (10.00% a year).

Proposed (18 + 14 words):

> Looking back at the 2 methods you selected, none of them averaged more than cash (10.00% a year). Minimum variance was the steadiest mix, with swings (volatility) of about 11.0% a year.

Templates in the code: `NONE_ABOVE_CASH`, `LOOKING_BACK_SELECTED`.

### B4. The same, two steadiest

Case: JNJ, JPM, PG, WMT; 28 Nov 2022 to 27 Nov 2023; risk-free rate 10.00%; max weight 35%; sample covariance; methods ticked: Minimum variance, Inverse volatility.

Current (36 words):

> Looking back at the 2 methods you selected, Minimum variance and Inverse volatility were the steadiest mixes, with swings (volatility) of about 11.0% a year, and none of them averaged more than cash (10.00% a year).

Proposed (18 + 17 words):

> Looking back at the 2 methods you selected, none of them averaged more than cash (10.00% a year). Minimum variance and Inverse volatility were the steadiest mixes, with swings (volatility) of about 11.0% a year.

Templates in the code: `NONE_ABOVE_CASH`, `LOOKING_BACK_SELECTED`, `WERE`.

### C1. Two methods land on the same portfolio

Case: WMT, XOM; 27 Nov 2023 to 27 Nov 2026; risk-free rate 10.00%; max weight 100%; sample covariance; methods ticked: Risk parity, Inverse volatility.

Current (23 words):

> Risk parity and Inverse volatility land on the same portfolio here: that portfolio averaged 27.8% a year with swings (volatility) of about 17.0%.

Proposed (11 + 11 words):

> Risk parity and Inverse volatility land on the same portfolio here. It averaged 27.8% a year, with swings (volatility) of about 17.0%.

Templates in the code: `SAME_PORTFOLIO`.

### C2. Two methods land on the same portfolio because of the cap

Case: AAPL, HD, KO, PG; 27 Nov 2023 to 26 Nov 2025; risk-free rate 10.00%; max weight 26%; sample covariance; methods ticked: Minimum variance, Risk parity.

Current (29 words):

> Minimum variance and Risk parity land on the same portfolio here, because the cap sets the weights: that portfolio averaged 12.9% a year with swings (volatility) of about 13.6%.

Proposed (17 + 11 words):

> Minimum variance and Risk parity land on the same portfolio here, because the cap sets the weights. It averaged 12.9% a year, with swings (volatility) of about 13.6%.

Templates in the code: `SAME_PORTFOLIO`, `BECAUSE_OF_THE_CAP`.

### C3. Every method lands on equal weights (cap at 1/N)

Case: JNJ, KO, PG, WMT; 29 Nov 2021 to 27 Nov 2026; risk-free rate 4.15%; max weight 25%; sample covariance; methods ticked: all five.

Current (32 words):

> All 5 methods land on the same portfolio here, because the cap sets the weights: 25.0% in each of the 4 assets, averaging 15.8% a year with swings (volatility) of about 14.3%.

Proposed (22 + 11 words):

> All 5 methods land on the same portfolio here, because the cap sets the weights: 25.0% in each of the 4 assets. It averaged 15.8% a year, with swings (volatility) of about 14.3%.

Templates in the code: `SAME_PORTFOLIO_EQUAL`, `ALL_OF_THEM`, `BECAUSE_OF_THE_CAP`.

### C4. The ticked methods land on one portfolio, one without a result

Case: JPM, UNH, XOM; 27 Nov 2024 to 27 Nov 2026; risk-free rate 10.00%; max weight 35%; sample covariance; methods ticked: Minimum variance, Maximum Sharpe, Risk parity. No result in the run itself: Maximum Sharpe.

Current (35 words):

> Of the 3 methods you selected, 2 could be computed; they land on the same portfolio here, because the cap sets the weights: that portfolio averaged 9.2% a year with swings (volatility) of about 18.9%.

Proposed (23 + 11 words):

> Of the 3 methods you selected, 2 could be computed; they land on the same portfolio here, because the cap sets the weights. It averaged 9.2% a year, with swings (volatility) of about 18.9%.

Templates in the code: `SAME_PORTFOLIO`, `THOSE_SELECTED_AND_COMPUTED`, `BECAUSE_OF_THE_CAP`.

### D1. One method ticked

Case: the ten stocks of the ready-made example; 29 Nov 2021 to 27 Nov 2026; risk-free rate 4.15%; max weight 30%; sample covariance; methods ticked: Risk parity.

Current (15 words):

> Risk parity averaged 15.1% a year over this period, with swings (volatility) of about 12.8%.

Proposed: unchanged.

Templates in the code: `ONE_SELECTED`.

### D2. One method ticked, without a result

Case: HD, JPM, PG; 29 Nov 2021 to 25 Nov 2022; risk-free rate 10.00%; max weight 35%; sample covariance; methods ticked: Maximum Sharpe. No result in the run itself: Maximum Sharpe.

Current (10 words):

> Maximum Sharpe has no result for these assets and settings.

Proposed: unchanged.

Templates in the code: `ONE_SELECTED_NO_RESULT`.

### D3. Only one of the ticked methods has a result

Case: HD, JPM, PG; 29 Nov 2021 to 25 Nov 2022; risk-free rate 10.00%; max weight 35%; sample covariance; methods ticked: Equal weight, Maximum Sharpe. No result in the run itself: Maximum Sharpe.

Current (23 words):

> Of the 2 methods you selected, only Equal weight could be computed: it averaged -6.9% a year with swings (volatility) of about 22.1%.

Proposed: unchanged.

Templates in the code: `ONE_SOLVED`, `SELECTED`.

### D4. Only one of all five has a result

Case: the ten stocks of the ready-made example; 29 Nov 2021 to 27 Nov 2026; risk-free rate 4.15%; max weight 30%; sample covariance; methods ticked: all five. Without a result, as if the solver had found no answer: Minimum variance, Maximum Sharpe, Risk parity, Inverse volatility.

Current (17 words):

> Only Equal weight could be computed: it averaged 14.8% a year with swings (volatility) of about 13.3%.

Proposed: unchanged.

Templates in the code: `ONE_SOLVED`.

### E1. A single asset, all five

Case: JPM; 27 Nov 2023 to 27 Nov 2024; risk-free rate 4.15%; max weight 100%; sample covariance; methods ticked: all five.

Current (26 words):

> With a single asset there is nothing to split: every method holds 100% of JPM, which averaged 53.7% a year with swings (volatility) of about 23.0%.

Proposed (15 + 11 words):

> With a single asset there is nothing to split: every method holds 100% of JPM. It averaged 53.7% a year, with swings (volatility) of about 23.0%.

Templates in the code: `SINGLE_ASSET`.

### E2. A single asset, some ticked

Case: JPM; 27 Nov 2023 to 27 Nov 2024; risk-free rate 4.15%; max weight 100%; sample covariance; methods ticked: Equal weight, Minimum variance.

Current (21 words):

> Equal weight and Minimum variance each hold 100% of JPM, which averaged 53.7% a year with swings (volatility) of about 23.0%.

Proposed: unchanged.

Templates in the code: `SINGLE_ASSET_HELD`.

### E3. A single asset below cash

Case: PG; 27 Nov 2024 to 26 Nov 2025; risk-free rate 4.15%; max weight 100%; sample covariance; methods ticked: Equal weight, Maximum Sharpe. No result in the run itself: Maximum Sharpe.

Current (28 words):

> Equal weight holds 100% of PG, which averaged -14.9% a year with swings (volatility) of about 18.5%; Maximum Sharpe has no result because that return was below cash.

Proposed (17 + 11 words):

> Equal weight holds 100% of PG, which averaged -14.9% a year with swings (volatility) of about 18.5%. Maximum Sharpe has no result because that return was below cash.

Templates in the code: `SINGLE_ASSET_HELD`, `HAS_NO_RESULT`, `BELOW_CASH`.

### E4. A single asset, two methods without a result

Case: PG; 27 Nov 2024 to 26 Nov 2025; risk-free rate 4.15%; max weight 100%; sample covariance; methods ticked: Equal weight, Minimum variance, Maximum Sharpe. Without a result, as if the solver had found no answer: Minimum variance. No result in the run itself: Maximum Sharpe.

Current (25 words):

> Equal weight holds 100% of PG, which averaged -14.9% a year with swings (volatility) of about 18.5%; Minimum variance and Maximum Sharpe have no result.

Proposed (17 + 8 words):

> Equal weight holds 100% of PG, which averaged -14.9% a year with swings (volatility) of about 18.5%. Minimum variance and Maximum Sharpe have no result.

Templates in the code: `SINGLE_ASSET_HELD`, `HAVE_NO_RESULT`.

### F1. No method has a result, all five

Case: the ten stocks of the ready-made example; 29 Nov 2021 to 27 Nov 2026; risk-free rate 4.15%; max weight 30%; sample covariance; methods ticked: all five. Without a result, as if the solver had found no answer: Equal weight, Minimum variance, Maximum Sharpe, Risk parity, Inverse volatility.

Current (12 words):

> None of the methods could be computed for these assets and settings.

Proposed: unchanged.

Templates in the code: `NO_RESULT`.

### F2. No method has a result, some ticked

Case: the ten stocks of the ready-made example; 29 Nov 2021 to 27 Nov 2026; risk-free rate 4.15%; max weight 30%; sample covariance; methods ticked: Equal weight, Minimum variance, Maximum Sharpe. Without a result, as if the solver had found no answer: Equal weight, Minimum variance, Maximum Sharpe, Risk parity, Inverse volatility.

Current (15 words):

> None of the 3 methods you selected could be computed for these assets and settings.

Proposed: unchanged.

Templates in the code: `NO_RESULT_SELECTED`.

### F3. No method ticked

Case: the ten stocks of the ready-made example; 29 Nov 2021 to 27 Nov 2026; risk-free rate 4.15%; max weight 30%; sample covariance; methods ticked: none.

Current (4 words):

> No method is selected.

Proposed: unchanged.

Templates in the code: `NOTHING_SELECTED`.


## Forms that do not split naturally

- **The long openers (A2 to A5, A8 to A10, A14, B2).** With "Looking back at the 3 methods you selected" or a tie in front, the best's sentence runs to 31 to 37 words. Recommended: the three-sentence text shown under each. The alternative is to keep two sentences and accept up to about 37 words in these forms. Decision for you.
- **One method or one portfolio is both (A10, A14, A15, A16).** The steadiest sentence has no figure ("It was also the steadiest mix.", "They were also the steadiest mixes."), because the figures were just given. For a shared portfolio (A15, A16) the answer first says that the methods land on one portfolio, then gives the best, then the steadiest: three short sentences.
- **None above cash (B3, B4).** Today the steadiest comes first and "none of them averaged more than cash" last. The proposal reverses the order, so that it reads best first like every other form.
- **No allowed mix beat cash (B1, B2).** Already in that order; the split falls at today's semicolon.
- **Same portfolio, single asset, one method (C, D, E).** There is no best and no steadiest, so they split only where they run long, at the natural break: after the portfolio is named (C), after the asset is named (E1), or before the methods with no result (E3, E4). C1 is 23 words today and is split only to read like C2 to C4; it could stay as it is. D1 to D4, E2 and F1 to F3 are unchanged.

## How it would be built, after approval

- **Templates** (`src/optimizer/narrative.py`): new wording for `BEST`, `TWO_TIED`, `WHILE_STEADIEST`, `ALSO_STEADIEST`, `BOTH_ALSO_STEADIEST`, `ONE_METHOD_IS_BOTH`, `SHARED_PORTFOLIO_IS_BOTH`, `NOTHING_BEATS_CASH`, `NONE_ABOVE_CASH`, `SAME_PORTFOLIO`, `SAME_PORTFOLIO_EQUAL`, `SINGLE_ASSET`, `HAS_NO_RESULT` and `HAVE_NO_RESULT`; the two "could be computed" openers become a short sentence of their own; one more template each for the best's figures in their own sentence; a steadiest template with "(volatility)" for use after three or more tied. `sentence()` capitalizes the start of every sentence. The choice of the three-sentence variant is made by counting words against one constant, 25, so it stays computed, not judged. The branching does not change.
- **Tests** (`tests/test_narrative.py`): every pinned answer is rewritten to the approved text; `assert_reads_well` checks each sentence (at most 25 words, with the stated exceptions) instead of one sentence; the helpers that find the best and the steadiest in an answer (`best_named`, `steadiest_named`) learn the two-sentence layout; the sweep over every selection and failure keeps its checks (only computed figures, "with hindsight" said once, the right methods named) and adds: best before steadiest, and "(volatility)" at the first "swings". The five pinned answers of the example in `tests/test_example_figures.py` are rewritten. The app tests compare the screen with the package's answer, so they need no new strings.
- **Words elsewhere** that say "one sentence": the methodology section "The sentence above the results", the README line "One sentence above the results says ...", and the comments in the app's answer component and stylesheet.
