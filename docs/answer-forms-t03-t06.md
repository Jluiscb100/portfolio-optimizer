# Below cash at the end (T03) and every method as steady (T06): the rule and every changed form, built

Approved by the owner on 4 Dec, questions 1, 2, 4 to 8 and 10 to 12 as recommended, with one change to question 9: no "about" twice, so every T06 sentence says "with swings near 24.7%" ("swings (volatility) near 11.0% a year" in the forms where nothing beat cash). Question 3 (cash on the Returns tab) is not in this version. Built the same day; every text below marked "built" was printed by the package as built (`one_sentence_answer(run, inputs, selected, prices=prices)`), and the forms are pinned word for word in `tests/test_narrative.py` (`CASH_FORMS`) on frozen prices: `tests/resources/frozen_cash_steady.csv` (a cut of the saved prices) and `tests/resources/frozen_crypto.csv` (the review's three cryptocurrencies, downloaded once from Yahoo Finance through `optimizer.data.get_prices`). The current texts are those of the package before the change. The questions below are kept as they were put to the owner.

The owner's decisions of 4 Dec: (T03) when the method named as best ended the period below what cash would have given, one more sentence follows its figures and says so, with the reason, in the owner's words: "Even so, 1 USD in it ended the period at 0.68 USD: with swings this large, the money grows less than the average suggests."; (T06) when every compared method ties as the steadiest, one short sentence instead of the list.

## How the texts were made

As in `docs/answer-forms-n06.md`: every text below was printed by code. The current text by the app's function (`one_sentence_answer` in `src/optimizer/narrative.py`, as it is on `wip/corrections-3`), the built one by the same function after the change, so the branching, the figures and their rounding are the app's.

- **Prices.** The saved prices of the ready-made example (`data/snapshots/preset_prices.csv`, last date 27 Nov 2026), with the sample covariance, for every case except the review's. The review's case (BTC-USD, ETH-USD, SOL-USD) is not in the saved file: its prices were downloaded once from Yahoo Finance through the package (`optimizer.data.get_prices`, 4 Dec 2021 to 4 Dec 2026, 1,827 daily prices, all three typed as cryptocurrency, so annualized with 365 days) and kept outside the repo. The review's figures (13.6%, 65.3%, 62.2%, 0.68 USD) come out exactly when the prices start on 5 Dec 2021; with 4 Dec 2021 included they are 13.5%, 65.3%, 62.2% and 0.67 USD. The cases below use 5 Dec 2021 to 4 Dec 2026, which matches the review.
- **Risk-free rate and cap.** As stated per case; every cap is one the slider can take (whole percent).
- **Methods without a result.** Where a case says so, that method's result was removed before the answer was written, as in the earlier documents.
- **Word counts.** Words between spaces, per sentence.

## The rule as built

### T03: the best ended below cash

1. **The ending value** is the package's `metrics.growth_of_one(prices, weights)`, last element: the same figure the Returns tab shows as "Ending value of 1 USD" (`app/components/tab_returns.py` calls that function and prints the last value with two decimals, "0.68 USD"). It is computed from the same prices as the inputs, so the answer needs the prices: `one_sentence_answer(run, inputs, selected, prices=None)`. The app has them where it builds the answer (`app/cache.py`, `answer(price_frame, ...)`), so the change there is one argument. Without `prices` (the tests built on synthetic results) the sentence is never added.
2. **What cash would have given**: 1 USD earning the risk-free rate of the Sharpe ratio, split evenly over the periods of the year the app annualizes with, on every daily return of the period: $(1 + r_f / P)^T$, with $P$ = `Inputs.periods_per_year` (252, or 365 when every asset is crypto) and $T$ the number of daily returns (prices minus one). This is the same basis as the Sharpe ratio: the average return there is the daily mean times $P$, so cash's daily return is $r_f / P$ and its average a year is exactly $r_f$. Built as `metrics.growth_of_cash(prices, rf, periods_per_year)`, a series like `growth_of_one`. Review case: $(1 + 0.0415/365)^{1825}$ = 1.2306, printed 1.23 USD. The alternative $(1 + r_f)^{T/P}$ gives 1.2255 there: close, but a different basis from the Sharpe ratio. Caveat for the Methodology page: the rate is today's slider value held for the whole period, not what Treasury bills actually paid then.
3. **The Returns tab shows nothing for cash today**: the growth chart has a dotted line at 1 USD (the starting value), and the summary has one column per method. So the sentence compares with a figure the screen does not show (question 3).
4. **When it applies.** The answer names a best (forms A: a method, a shared portfolio, a portfolio Maximum Sharpe leads with others "close", or tied portfolios), and the best's ending value is below cash's, judged on the printed values (two decimals) as the tie rule is judged on the table's: the sentence is never "1.35 USD (1.35 USD in cash)". Tied portfolios without Maximum Sharpe: only when every one of them ended below cash. Not in forms that name no best (one method, one asset, all methods on one portfolio, nothing above cash): question 5.
5. **Where it goes.** Right after the sentence that carries the best's figures ("... 13.6% a year on average, with swings (volatility) of about 65.3%." or "It averaged 13.6% a year, ..."), before "came close" and before the steadiest sentence.
6. **Wording.** Below 1 USD, the owner's sentence word for word (24 words). At or above 1 USD the money grew, so "ended the period at 1.03 USD" alone does not say it is below cash: the proposal adds cash's figure in brackets and drops "this large" (question 1). Tied portfolios: "1 USD in each ended the period at 0.67 USD or less", the highest of their ending values. Every variant is 25 words or fewer, so it never makes `say()` pick a longer plan for the other sentences.

| Case | Template | Words |
|---|---|---|
| One portfolio, below 1 USD | Even so, 1 USD in it ended the period at {ending}: with swings this large, the money grows less than the average suggests. | 24 |
| One portfolio, 1 USD or more | Even so, 1 USD in it ended the period at {ending} ({cash} in cash): with swings, money grows less than the average suggests. | 25 |
| Tied, all below 1 USD | Even so, 1 USD in each ended the period at {highest} or less: with swings this large, money grows less than the average suggests. | 25 |
| Tied, 1 USD or more | Even so, 1 USD in each ended the period at {highest} or less, below cash: with swings, money grows less than the average suggests. | 25 |

7. **The reason is always true.** The best has a Sharpe ratio above zero, so its average daily return is above cash's; if it still ended below cash, the only cause is that a compounded return is the average return less the effect of the swings (the average of $\ln(1 + r)$ is below that of $r$, more so the wider $r$ spreads). So "with swings, money grows less than the average suggests" holds in every case the rule fires. "This large" is a judgment, true at 35.8% and 65.3% (every below-1 case found) but odd at 12.9% (S2), hence its removal in the 1-USD-or-more forms.
8. **Number of sentences.** The sentence adds one. Most changed answers have three or four; five occur only when a ticked method has no result and the best's figures are already a sentence of their own (question 4).

### T06: every compared method is as steady

1. **When it applies.** There are at least two distinct portfolios (otherwise the answer is a "land on the same portfolio" form) and every one of them prints the lowest volatility (today's steadiest tie, at one decimal, unchanged).
2. **Wording.** "All {n} methods were about equally steady, with {swings} near {volatility}." with {n} the methods compared: the ticked ones with a result (after "Of the 5 methods, 4 could be computed." it says "All 4 methods"). With two: "Both methods were about equally steady, ..." (question 6). {swings} follows today's rule: "swings (volatility)" when the answer has not defined it yet.
3. **It replaces** whichever steadiest sentence the form had: the full list, "also the steadiest", "They were also the steadiest mixes.", "It was also the steadiest mix." after "came close", and, in the forms where nothing beat cash, "the steadiest mix was ..." and "... was the steadiest mix, with swings (volatility) of about 13.9% a year." (there it keeps "a year" and "(volatility)", as those forms do).
4. **Never in** the ready-made example: over the saved example at 3, 5 and 10 years, caps 15%, 20%, 30%, 50% and 100%, and every rate from 0% to 10% in steps of 0.25 points (615 answers), neither T03 nor T06 fires.

## Every form that changes: T03

### R1. The review's case, all five

Case: BTC-USD, ETH-USD, SOL-USD; 5 Dec 2021 to 4 Dec 2026 (Yahoo, downloaded once); 4.15%; max weight 38%; all five. Ending values: Maximum Sharpe 0.68 USD, every other method 0.64 to 0.67 USD; cash 1.23 USD.

Current (25 + 11):

> With hindsight, Maximum Sharpe earned the most above cash for the risk it took: 13.6% a year on average, with swings (volatility) of about 65.3%. Minimum variance was the steadiest mix, with swings of about 62.2%.

Built (25 + 24 + 11), word for word the owner's expected answer:

> With hindsight, Maximum Sharpe earned the most above cash for the risk it took: 13.6% a year on average, with swings (volatility) of about 65.3%. Even so, 1 USD in it ended the period at 0.68 USD: with swings this large, the money grows less than the average suggests. Minimum variance was the steadiest mix, with swings of about 62.2%.

### R2. Some ticked: the figures already a sentence of their own

Case: as R1; ticked: Minimum variance, Maximum Sharpe.

Current (20 + 11 + 11):

> Looking back at the 2 methods you selected, Maximum Sharpe earned the most above cash for the risk it took. It averaged 13.6% a year, with swings (volatility) of about 65.3%. Minimum variance was the steadiest mix, with swings of about 62.2%.

Built (20 + 11 + 24 + 11):

> Looking back at the 2 methods you selected, Maximum Sharpe earned the most above cash for the risk it took. It averaged 13.6% a year, with swings (volatility) of about 65.3%. Even so, 1 USD in it ended the period at 0.68 USD: with swings this large, the money grows less than the average suggests. Minimum variance was the steadiest mix, with swings of about 62.2%.

### R3. One method without a result

Case: as R1; all five ticked; without a result: Equal weight.

Current (8 + 25 + 11):

> Of the 5 methods, 4 could be computed. Looking back, Maximum Sharpe earned the most above cash for the risk it took: 13.6% a year on average, with swings (volatility) of about 65.3%. Minimum variance was the steadiest mix, with swings of about 62.2%.

Built (8 + 25 + 24 + 11):

> Of the 5 methods, 4 could be computed. Looking back, Maximum Sharpe earned the most above cash for the risk it took: 13.6% a year on average, with swings (volatility) of about 65.3%. Even so, 1 USD in it ended the period at 0.68 USD: with swings this large, the money grows less than the average suggests. Minimum variance was the steadiest mix, with swings of about 62.2%.

### R4. Five sentences

Case: JNJ, WMT, XOM; 26 Nov 2018 to 26 Nov 2021; 10.00%; max weight 38%; ticked: Equal weight, Minimum variance, Maximum Sharpe, Risk parity; without a result: Equal weight. The best is a shared portfolio that is also the steadiest (form A15), so today's answer already has four sentences.

Current (10 + 19 + 22 + 6):

> Of the 4 methods you selected, 3 could be computed. Looking back, Minimum variance and Maximum Sharpe land on the same portfolio here, because the cap sets the weights. It earned the most above cash for the risk it took: 11.7% a year on average, with swings (volatility) of about 19.7%. It was also the steadiest mix.

Built (10 + 19 + 22 + 25 + 6):

> Of the 4 methods you selected, 3 could be computed. Looking back, Minimum variance and Maximum Sharpe land on the same portfolio here, because the cap sets the weights. It earned the most above cash for the risk it took: 11.7% a year on average, with swings (volatility) of about 19.7%. Even so, 1 USD in it ended the period at 1.34 USD (1.35 USD in cash): with swings, money grows less than the average suggests. It was also the steadiest mix.

The same happens with two tied portfolios and a method without a result (R6 with Equal weight also ticked and without a result: 10 + 18 + 15 + 25 + 12).

### R5. Maximum Sharpe not ticked: another best

Case: as R1; ticked: Equal weight, Minimum variance, Risk parity, Inverse volatility.

Current (20 + 11 + 11):

> Looking back at the 4 methods you selected, Equal weight earned the most above cash for the risk it took. It averaged 12.3% a year, with swings (volatility) of about 64.9%. Minimum variance was the steadiest mix, with swings of about 62.2%.

Built (20 + 11 + 24 + 11):

> Looking back at the 4 methods you selected, Equal weight earned the most above cash for the risk it took. It averaged 12.3% a year, with swings (volatility) of about 64.9%. Even so, 1 USD in it ended the period at 0.64 USD: with swings this large, the money grows less than the average suggests. Minimum variance was the steadiest mix, with swings of about 62.2%.

### R6. Two tied for the best

Case: as R1; ticked: Risk parity, Inverse volatility (0.67 USD each, 0.6671 and 0.6665).

Current (24 + 15 + 12):

> Looking back at the 2 methods you selected, Risk parity and Inverse volatility tied for the most above cash for the risk they took. They averaged 11.7% and 11.6% a year, with swings (volatility) of about 62.8% and 62.7%. Inverse volatility was also the steadiest mix, with swings of about 62.7%.

Built (24 + 15 + 25 + 12):

> Looking back at the 2 methods you selected, Risk parity and Inverse volatility tied for the most above cash for the risk they took. They averaged 11.7% and 11.6% a year, with swings (volatility) of about 62.8% and 62.7%. Even so, 1 USD in each ended the period at 0.67 USD or less: with swings this large, money grows less than the average suggests. Inverse volatility was also the steadiest mix, with swings of about 62.7%.

### S1. Saved prices, below 1 USD

Case: JNJ, JPM, KO, XOM; 27 Nov 2019 to 27 Nov 2020; 4.15%; max weight 30%; all five. Maximum Sharpe 0.99 USD, cash 1.04 USD; every other method 0.91 to 0.95 USD. The only below-1 case found in the saved prices.

Current (25 + 11):

> With hindsight, Maximum Sharpe earned the most above cash for the risk it took: 5.2% a year on average, with swings (volatility) of about 35.8%. Minimum variance was the steadiest mix, with swings of about 35.0%.

Built (25 + 24 + 11):

> With hindsight, Maximum Sharpe earned the most above cash for the risk it took: 5.2% a year on average, with swings (volatility) of about 35.8%. Even so, 1 USD in it ended the period at 0.99 USD: with swings this large, the money grows less than the average suggests. Minimum variance was the steadiest mix, with swings of about 35.0%.

### S2. Saved prices, above 1 USD, small swings

Case: HD, JNJ, KO, PG, UNH; 28 Nov 2022 to 27 Nov 2023; 4.15%; max weight 30%; all five. Maximum Sharpe 1.03 USD, cash 1.04 USD.

Current (25 + 11):

> With hindsight, Maximum Sharpe earned the most above cash for the risk it took: 4.2% a year on average, with swings (volatility) of about 12.9%. Minimum variance was the steadiest mix, with swings of about 11.3%.

Built (25 + 25 + 11):

> With hindsight, Maximum Sharpe earned the most above cash for the risk it took: 4.2% a year on average, with swings (volatility) of about 12.9%. Even so, 1 USD in it ended the period at 1.03 USD (1.04 USD in cash): with swings, money grows less than the average suggests. Minimum variance was the steadiest mix, with swings of about 11.3%.

With the owner's wording unchanged it would read "Even so, 1 USD in it ended the period at 1.03 USD: with swings this large, ..." which does not say the 1.03 USD is below anything, and calls 12.9% swings large.

### S3. Saved prices, a shared portfolio that is both the best and the steadiest

Case: JNJ, WMT, XOM; 26 Nov 2018 to 26 Nov 2021; 10.00%; max weight 38% (the default for three assets); all five. 1.34 USD against 1.35 USD.

Current (21 + 22 + 6):

> With hindsight, Minimum variance, Maximum Sharpe and Inverse volatility land on the same portfolio here, because the cap sets the weights. It earned the most above cash for the risk it took: 11.7% a year on average, with swings (volatility) of about 19.7%. It was also the steadiest mix.

Built (21 + 22 + 25 + 6):

> With hindsight, Minimum variance, Maximum Sharpe and Inverse volatility land on the same portfolio here, because the cap sets the weights. It earned the most above cash for the risk it took: 11.7% a year on average, with swings (volatility) of about 19.7%. Even so, 1 USD in it ended the period at 1.34 USD (1.35 USD in cash): with swings, money grows less than the average suggests. It was also the steadiest mix.

At 39% the same case gives 1.3481 USD against 1.3498 USD, both printed 1.35 USD: no sentence, by rule 4.

### S4. Saved prices, above 1 USD, large swings

Case: MSFT, PG, WMT; 29 Nov 2021 to 27 Nov 2023; 10.00%; max weight 100%; all five. Maximum Sharpe 1.15 USD, cash 1.22 USD. Equal weight ended slightly higher (1.1463 against 1.1453 USD), also below cash.

Current (25 + 11):

> With hindsight, Maximum Sharpe earned the most above cash for the risk it took: 11.6% a year on average, with swings (volatility) of about 31.1%. Minimum variance was the steadiest mix, with swings of about 16.6%.

Built (25 + 25 + 11):

> With hindsight, Maximum Sharpe earned the most above cash for the risk it took: 11.6% a year on average, with swings (volatility) of about 31.1%. Even so, 1 USD in it ended the period at 1.15 USD (1.22 USD in cash): with swings, money grows less than the average suggests. Minimum variance was the steadiest mix, with swings of about 16.6%.

### Not found: Maximum Sharpe "came close" with T03

The rule covers it (the sentence goes after Maximum Sharpe's figures, before "came close"), but no case was found on the saved prices at a cap the slider can take: 2,500 random tie-prone selections (three to five stocks, one to three years, caps from 1/N to 60%, rates 4.15% to 10%) gave none. With an unreachable cap (38.33%, JNJ, WMT, XOM as S3) it reads: "With hindsight, the portfolio shared by Minimum variance and Maximum Sharpe earned the most above cash for the risk it took. Even so, 1 USD in it ended the period at 1.34 USD (1.35 USD in cash): with swings, money grows less than the average suggests. Risk parity and Inverse volatility came close, within 0.01 in Sharpe ratio. Minimum variance, Maximum Sharpe and Inverse volatility were also the steadiest mixes, with swings (volatility) of about 19.6%." (21 + 25 + 12 + 18 words; today it is 21 + 12 + 18.) Here the best's figures are not in the answer, so "with swings" refers to swings not yet given; the alternative is to give the figures as a sentence of their own first, which makes five sentences.

## Every form that changes: T06

### Q1. The owner's case

Case: `?assets=AAPL+MSFT` with the app's defaults read on the saved prices: AAPL, MSFT; 29 Nov 2021 to 27 Nov 2026 (5 years); 4.15%; max weight 55% (the default for two assets, 1/2 + 5 points); all five. Volatilities 24.72% for four methods and 24.74% for Maximum Sharpe, all printed 24.7%. The app downloads fresh prices for this selection; these figures are the saved file's and reproduce the review's 24.7%.

Current (25 + 20):

> With hindsight, Maximum Sharpe earned the most above cash for the risk it took: 17.0% a year on average, with swings (volatility) of about 24.7%. Equal weight, Minimum variance, Maximum Sharpe, Risk parity and Inverse volatility were the steadiest mixes, with swings of about 24.7%.

Built (25 + 11):

> With hindsight, Maximum Sharpe earned the most above cash for the risk it took: 17.0% a year on average, with swings (volatility) of about 24.7%. All 5 methods were about equally steady, with swings near 24.7%.

### Q2. Two ticked

Case: as Q1; ticked: Equal weight, Maximum Sharpe.

Current (20 + 11 + 14):

> Looking back at the 2 methods you selected, Maximum Sharpe earned the most above cash for the risk it took. It averaged 17.0% a year, with swings (volatility) of about 24.7%. Equal weight and Maximum Sharpe were the steadiest mixes, with swings of about 24.7%.

Built (20 + 11 + 10):

> Looking back at the 2 methods you selected, Maximum Sharpe earned the most above cash for the risk it took. It averaged 17.0% a year, with swings (volatility) of about 24.7%. Both methods were about equally steady, with swings near 24.7%.

"All 2 methods", as the plain count would give, is not used (question 6).

### Q3. One method without a result

Case: as Q1; all five ticked; without a result: Equal weight.

Current (8 + 25 + 18):

> Of the 5 methods, 4 could be computed. Looking back, Maximum Sharpe earned the most above cash for the risk it took: 17.0% a year on average, with swings (volatility) of about 24.7%. Minimum variance, Maximum Sharpe, Risk parity and Inverse volatility were the steadiest mixes, with swings of about 24.7%.

Built (8 + 25 + 11):

> Of the 5 methods, 4 could be computed. Looking back, Maximum Sharpe earned the most above cash for the risk it took: 17.0% a year on average, with swings (volatility) of about 24.7%. All 4 methods were about equally steady, with swings near 24.7%.

### Q4. After two tied for the best ("They were also the steadiest mixes.")

Case: JPM, KO, MSFT; 27 Nov 2020 to 25 Nov 2022; 10.00%; max weight 60%; ticked: Risk parity, Inverse volatility (form A9's case).

Current (24 + 15 + 6):

> Looking back at the 2 methods you selected, Risk parity and Inverse volatility tied for the most above cash for the risk they took. They averaged 12.6% and 12.6% a year, with swings (volatility) of about 17.5% and 17.5%. They were also the steadiest mixes.

Built (24 + 15 + 10):

> Looking back at the 2 methods you selected, Risk parity and Inverse volatility tied for the most above cash for the risk they took. They averaged 12.6% and 12.6% a year, with swings (volatility) of about 17.5% and 17.5%. Both methods were about equally steady, with swings near 17.5%.

The built sentence is longer than today's and repeats a figure just given (question 7: approved).

### Q5. After "came close"

Case: PG, UNH, XOM; 27 Nov 2023 to 27 Nov 2024; 4.15%; max weight 45%; ticked: Equal weight, Minimum variance, Maximum Sharpe; without a result: Equal weight (form N3's case).

Current (10 + 25 + 9 + 15):

> Of the 3 methods you selected, 2 could be computed. Looking back, Maximum Sharpe earned the most above cash for the risk it took: 18.7% a year on average, with swings (volatility) of about 11.6%. Minimum variance came close, within 0.01 in Sharpe ratio. Minimum variance and Maximum Sharpe were also the steadiest mixes, with swings of about 11.6%.

Built (10 + 25 + 9 + 10):

> Of the 3 methods you selected, 2 could be computed. Looking back, Maximum Sharpe earned the most above cash for the risk it took: 18.7% a year on average, with swings (volatility) of about 11.6%. Minimum variance came close, within 0.01 in Sharpe ratio. Both methods were about equally steady, with swings near 11.6%.

### Q6. A shared portfolio among them

Case: WMT, XOM; 27 Nov 2023 to 27 Nov 2026; 10.00%; max weight 100%; ticked: Equal weight, Risk parity, Inverse volatility (form C1's case). The count is of methods, so three, though there are two portfolios.

Current (27 + 11 + 16):

> Looking back at the 3 methods you selected, the portfolio shared by Risk parity and Inverse volatility earned the most above cash for the risk it took. It averaged 27.8% a year, with swings (volatility) of about 17.0%. Equal weight, Risk parity and Inverse volatility were the steadiest mixes, with swings of about 17.0%.

Built (27 + 11 + 11):

> Looking back at the 3 methods you selected, the portfolio shared by Risk parity and Inverse volatility earned the most above cash for the risk it took. It averaged 27.8% a year, with swings (volatility) of about 17.0%. All 3 methods were about equally steady, with swings near 17.0%.

### Q7. Nothing above cash

Case: HD, JPM, PG; 29 Nov 2021 to 25 Nov 2022; 10.00%; max weight 35%; ticked: Minimum variance, Risk parity (form B2's case).

Current (23 + 25):

> No mix of these assets within the limits averaged more than cash (10.00% a year), so there is no best trade-off to show. Looking back at the 2 methods you selected, the steadiest mixes were Minimum variance and Risk parity, with swings (volatility) of about 22.0% a year.

Built (23 + 20):

> No mix of these assets within the limits averaged more than cash (10.00% a year), so there is no best trade-off to show. Looking back at the 2 methods you selected, both were about equally steady, with swings (volatility) near 22.0% a year.

After that opener the sentence says "both", not "both methods" (question 6, approved).

Case: JNJ, JPM, PG, WMT; 28 Nov 2022 to 27 Nov 2023; 10.00%; max weight 35%; ticked: Minimum variance, Inverse volatility (form B4's case).

Current (18 + 17):

> Looking back at the 2 methods you selected, none of them averaged more than cash (10.00% a year). Minimum variance and Inverse volatility were the steadiest mixes, with swings (volatility) of about 11.0% a year.

Built (18 + 13):

> Looking back at the 2 methods you selected, none of them averaged more than cash (10.00% a year). Both methods were about equally steady, with swings (volatility) near 11.0% a year.

### T03 and T06 together

The rule allows it (the T03 sentence after the best's figures, then "All N methods were about equally steady ..."), but no case in the sweep has both: where every method is as steady, the best's swings are close to the others' and it did not end below cash.

## Forms that do not change

- **The ready-made example**, every period, cap and rate tried (see T06 rule 4): no T03, no T06.
- **Forms that name no best** (one method ticked, only one with a result, a single asset, all methods on one portfolio): T03 is not added (question 5); T06 cannot apply (one portfolio).
- **Best at or above cash**, including when another method ended below cash: T03 speaks only for the best.
- **A steadiest tie that leaves out at least one portfolio**: today's list stays.

## Sweep

Run on the proposed texts before the build; the built rule changes the same answers (only the T06 wording moved from "of about" to "near", one word shorter). After the build, `test_below_cash_and_equally_steady_over_every_selection` in `tests/test_narrative.py` repeats the check on four of these cases (the crypto case, S3, S4 and Q1; every selection, with no method or one method without a result): no new sentence over 25 words, at most five sentences, the T03 sentence right after the best's figures with only computed figures; and `test_the_example_never_ends_below_cash_or_all_as_steady` in `tests/test_example_figures.py` the 615 example answers.

Method as for N06: the 20 cases of `docs/answer-forms.md` that come from the saved prices (A1, A5 to A13, A15, A16, B1 to B3, C1, C3, C4, E1, E3), plus Q1 (AAPL, MSFT), S1 to S4 (the T03 cases found in the saved prices) and R1 (the review's crypto case, downloaded); for each, every selection of methods (31) and every set of methods without a result (32), 992 answers per case, 25,792 in all, each written by the current function and by the proposed one.

- **Answers that change: 2,292 (8.9%).** T03: 1,187 (S1 175, S2 175, S3 286, S4 175, R1 376). T06: 1,105 (A5 63, A7 90, A8 27, A9 27, A10 27, A12 63, A13 111, B2 120, B3 27, C1 174, Q1 349, S1 27). No answer has both. Nothing changes in A1 (the example), A6, A11, A15, A16, B1, C3, C4, E1, E3.
- **Sentences** in the changed answers: 97 have two, 843 three, 1,293 four, **59 five** (S3 35, R1 24), all with a method without a result and the "could be computed" count as a sentence of its own (R4).
- **Sentence length.** No answer gets a sentence over 25 words that it did not have (0 of 2,292): every T03 sentence is 24 or 25 words, every T06 sentence 10 to 14 as built. 40 changed answers keep a sentence over 25 words they already had (the longest 29 words, A13, "Looking back at the 4 methods you selected, the portfolio shared by ...", untouched by the rule).
- **Figures.** T06 adds no number. T03 adds the ending value, and cash's when the ending is 1 USD or more; each is formatted from `growth_of_one` or from the cash growth. Below-cash ties: 36 answers (R1 with Maximum Sharpe not ticked or without a result), every one "0.67 USD or less".
- **The printed rule (T03 rule 4)** keeps the sentence out of 238 answers where the best ended below cash by less than half a cent, so both print the same: A16 (63) and B3 (175).
- **How often T03 fires** on the saved prices: the random search that found S1 to S4 ran 5,880 cases (two to five of the ten stocks, one to five years, rates 4.15% and 10%, caps 100% and the default) and found 62, about 1%. Of the 39 whose answers were kept, 32 are at 10.00% and 7 at 4.15%, and only S1 ends below 1 USD. On stocks the typical case is a best that averaged just above a high rate; the review's crypto case is the typical below-1 one.

## Questions for the owner (answered on 4 Dec)

Recommendation: approve T03 and T06 as above. Where the owner's words are kept as given: R1 to R3, R5, S1 (T03 below 1 USD) and Q1, Q3 (T06).

1. **T03 at or above 1 USD (S2 to S4, R4).** The condition stays "below cash", as decided. But "ended the period at 1.03 USD: with swings this large, ..." does not say it was below cash and calls 12.9% swings large. Recommended: "Even so, 1 USD in it ended the period at 1.03 USD (1.04 USD in cash): with swings, money grows less than the average suggests." (25 words). Alternatives: the owner's sentence word for word in every case; or only below 1 USD, which would drop all but one (S1) of the stock cases found.
2. **Cash.** Recommended: $(1 + r_f / P)^T$, the Sharpe ratio's own basis (rule T03.2), in a new `metrics` function, and a line on the Methodology page saying that cash is today's rate held over the whole period. Alternative: $(1 + r_f)^{T/P}$ (1.2255 against 1.2306 in R1).
3. **Show cash on the Returns tab.** The sentence names a figure the screen does not show (below 1 USD it does not even print it). Recommended: yes, a "Cash" line on the growth chart and a "Cash" column in the summary, from the same function (app-builder's work, a separate item). Alternative: leave the tab as is. *Answer: not in this version; an idea for later.*
4. **Five sentences (R4, 59 answers in the sweep).** Only with a method without a result, which on screen happens only when a solver fails. Recommended: accept, and the two-to-four rule becomes "two to five, five only then". Alternative: leave the T03 sentence out there, which hides the fact in exactly the cases already longest.
5. **Forms that name no best** (one method ticked, only one with a result, a single asset, all methods on one portfolio) also print "averaged 13.6% a year" and can end below cash. Recommended: leave them out now, as decided ("the method named as best"); the same sentence fits them later without new wording. Alternative: include them in this merge (texts to be printed first).
6. **Two methods (Q2, Q4, Q5, Q7).** "All 2 methods" reads oddly. Recommended: "Both methods were about equally steady, ...". After the opener "Looking back at the 2 methods you selected," (Q7) it repeats; recommended there: "... both were about equally steady".
7. **T06 after "They were also the steadiest mixes." or "It was also the steadiest mix."** (Q4). Today's sentence is shorter and already says it; T06 adds the figure and is the same words everywhere. Recommended: T06 everywhere, for one rule. Alternative: keep today's short sentence where it exists.
8. **Ties (R6).** Recommended: the sentence only when every tied portfolio ended below cash, with the highest ending: "1 USD in each ended the period at 0.67 USD or less". Alternative: leave ties out.
9. **"About equally steady, with swings of about"** has "about" twice (the owner's wording). Recommended: keep it. Alternative: "All 5 methods were equally steady, with swings of about 24.7%." *Answer: changed: "All 5 methods were about equally steady, with swings near 24.7%.", and "swings (volatility) near ... a year" where nothing beat cash.*
10. **Where T03 goes.** Recommended: right after the best's figures, as decided, also before "It was also the steadiest mix." (S3, R4), where "with swings ... It was also the steadiest mix" may read as a contrast; it is true (the others swung more). Alternative there: put T03 last.
11. **"Money" or "the money" outside the owner's own form.** The owner's sentence says "the money grows less than the average suggests". The proposed variants drop "the" so as to stay within 25 words: the tie below 1 USD ("Even so, 1 USD in each ended the period at 0.67 USD or less: with swings this large, money grows less than the average suggests.", 25 words; with "the money" it is 26) and the two 1-USD-or-more forms (25 words each; 26 with "the"). A T03 sentence over 25 words would push `say()` into its longest plan for the whole answer, splitting the best's figures off where they fit today. Recommended: drop "the" in those three variants only, and keep the owner's sentence word for word below 1 USD for one portfolio. Alternative: "the money" everywhere, with the T03 sentence exempt from the 25-word rule (26 words at most).
12. **What T06 counts.** Part 11 says "the count follows the ticked methods". The proposal counts the ticked methods that have a result, the methods actually compared. The two differ only when a ticked method has no result: after "Of the 5 methods, 4 could be computed." the proposal says "All 4 methods were about equally steady" (Q3); counting the ticked ones would say "All 5 methods", one of which has no volatility to compare. Recommended: count those with a result. Alternative: "All 4 methods that could be computed were about equally steady" (one sentence longer by four words, and repeating the count sentence).
