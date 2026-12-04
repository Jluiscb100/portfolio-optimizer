# Maximum Sharpe named alone when it ties (N06): every affected form, current and built

Approved by the owner on 4 Dec, questions 1, 2, 3, 5 and 6 as recommended, with one change to question 4: "came within 0.01 of its Sharpe" could read as the method's own Sharpe ratio, so every form says "Minimum variance came close, within 0.01 in Sharpe ratio." Built the same day; every text below marked "built" was printed by the package as built.

Today the answer names every portfolio whose Sharpe ratio prints the same at two decimals as the highest, and says they "tied for the most above cash". When Maximum Sharpe is among them that is not quite true: Maximum Sharpe has the highest Sharpe ratio by construction, and the others are only close to it. The owner's decision (3 Dec): in that case name Maximum Sharpe alone and say the others came close; a true tie (the same weights) keeps today's wording. This document gives the rule as built, every form it changes with its current and built text, a sweep, and the questions as they were put to the owner.

## How the texts were made

As in `docs/answer-forms.md`: every text below was printed by code, not typed. The current text by the app's function before the change (`one_sentence_answer` in `src/optimizer/narrative.py`, as it was on `wip/corrections-2` at `874c067`), the built one by the same function after it, so the branching, the figures and their rounding are the app's. The built texts are pinned in `tests/test_narrative.py` (`TIE_FORMS`), on a frozen cut of the same saved prices (`tests/resources/frozen_ties.csv`) that the monthly refresh never touches.

- **Prices.** The saved prices file of the ready-made example (`data/snapshots/preset_prices.csv`, last date 27 Nov 2026), with the sample covariance. The cases are the ones `docs/answer-forms.md` found for the tie forms (A8 to A13), so the current texts here are the approved texts of 3 Dec.
- **Risk-free rate.** 4.15% (the saved T-bill rate) or 10.00% (the top of the slider), as stated in each case.
- **Methods without a result.** Where a case says "without a result, as if the solver had found no answer", that method's result was removed before the answer was written. It cannot be set from the screen; it is the only way to show those forms.
- **Word counts.** Words between spaces, per sentence, for example "25 + 8 + 11 words".

To reproduce a case with the package (the built text):

```python
import pandas as pd
from optimizer.data import SNAPSHOT_PATH
from optimizer.estimators import build_inputs
from optimizer.metrics import run_all
from optimizer.narrative import one_sentence_answer

prices = pd.read_csv(SNAPSHOT_PATH, index_col=0, parse_dates=True)
inputs = build_inputs(prices.loc["2023-11-27":"2026-11-27", ["AAPL", "JNJ", "KO"]], 0.0415, 0.45)
print(one_sentence_answer(run_all(inputs), inputs))  # case N1
```

## The rule

1. **When it applies.** Maximum Sharpe is in scope (ticked) and has a result, and its portfolio is among the portfolios tied for the best Sharpe ratio (those whose ratio prints the same at two decimals as the highest and is above zero, today's tie rule, unchanged), and at least one other tied portfolio has different weights. Then the first sentence names Maximum Sharpe's portfolio alone with the singular wording ("earned the most above cash for the risk it took"), and a new short sentence names the others: "{others} came close, within 0.01 in Sharpe ratio."
2. **"The same weights".** The package already decides this in one place: `same_weights`, every weight within `SAME_WEIGHTS_TOLERANCE` = 0.000001 (0.0001 percentage points) in absolute terms, which `distinct_portfolios` uses to group methods that land on one portfolio. The rule reuses it, so the answer, the "land on the same portfolio" forms and the shared-portfolio labels can never disagree. The tolerance sits far from both sides of the real cases: across every case below and the review's case, methods on the same portfolio as Maximum Sharpe differ from it by at most 0.0000000000000002 in any weight (rounding noise), and the closest tied portfolio with other weights differs by 0.0017 (A13, Risk parity, 0.17 points). Any tolerance between those two gives the same answers.
3. **A true tie.** Methods that share Maximum Sharpe's weights are one portfolio with it, so they are never "close" to it. If every tied method shares its weights, there is only one tied portfolio and today's text stays (forms A5 and A15 of `docs/answer-forms.md`: "the portfolio shared by Maximum Sharpe and Inverse volatility earned the most...", or "... land on the same portfolio here"). This also means that once the rule is built, "tied" is never said of Maximum Sharpe: today the tied portfolios always have different weights, because methods with the same weights are already grouped into one.
4. **A mix (some tied methods identical to Maximum Sharpe, some not).** It occurs: A12 and A13. Maximum Sharpe's portfolio is named as it is named everywhere else, "the portfolio shared by Minimum variance and Maximum Sharpe", and only the methods with other weights came close. If two of those share a portfolio with each other, they are named as one: "The portfolio shared by Risk parity and Inverse volatility came close, within 0.01 in Sharpe ratio." (A11).
5. **Maximum Sharpe not ticked, or without a result.** No method is best by construction, so the rule does not apply and today's "tied" wording stays (forms U1 and U2 below).
6. **"Within 0.01".** Always the same figure, the smallest step the table prints, computed as `format_sharpe(10 ** -SHARPE_DECIMALS)`, so it follows the table's precision if that ever changes. It is always true: two ratios that print the same at two decimals are less than 0.01 apart. The actual gap rounded to two decimals would usually print "0.00" (it is 0.0001 to 0.0077 in the cases below), which reads as no gap at all, so it is not used.
7. **The figures.** The first sentence keeps the best's figures where the sentence fits in 25 words, exactly like the main form (A1): "With hindsight, Maximum Sharpe earned the most above cash for the risk it took: 23.6% a year on average, with swings (volatility) of about 13.8%." That is 25 words. Where it would pass 25 (a longer opener, or a shared-portfolio label), the figures are dropped and the sentence is the claim alone, as in the owner's model; the steadiest sentence then says "swings (volatility)". The close methods get no figures: they are in the table. Today, two tied portfolios show both sets of figures; the second set goes, which is a deliberate loss.
8. **Length and structure.** The 25-word rule (`MAX_WORDS`) and the order of plans in `say()` are unchanged: first the best with figures, then the claim alone; when a ticked method has no result, the count "Of the 5 methods, 4 could be computed." becomes a sentence of its own as today. Changed answers have three sentences, or four with that count. The two-to-four rule holds in every answer of the sweep.
9. **The steadiest sentence.** Today's rule: "was also the steadiest" when every steadiest portfolio has already been named (here: Maximum Sharpe's or a close one), else "was the steadiest". One change: when the steadiest are exactly the methods just named as close, the sentence starts "It was also the steadiest mix" (one portfolio) or "They were also the steadiest mixes" (several), so the name is not repeated twice in a row (N2, N7, N8). In every other case the steadiest are named in full; "they" alone, as today's A10 and A13, would now point to the close methods only and is not used.
10. **Unchanged.** The tie rule itself (what counts as tied), the steadiest tie, the "none above cash" and "no mix beat cash" forms, the shared-portfolio forms, and every form without a comparison. A side effect stays as today, since the tie is the table's: a method 0.0067 below Maximum Sharpe that prints one step lower (A8, Risk parity, 1.40 against 1.41) is not named, while one 0.0027 below that prints the same is.

## Every form that changes

### N1. Maximum Sharpe tied with one other portfolio

Case: AAPL, JNJ, KO; 27 Nov 2023 to 27 Nov 2026; risk-free rate 4.15%; max weight 45%; sample covariance; methods ticked: all five. Sharpe ratios: Maximum Sharpe 1.4115, Inverse volatility 1.4088 (both print 1.41). Form A8 of 3 Dec.

Current (18 + 15 + 11 words):

> With hindsight, Maximum Sharpe and Inverse volatility tied for the most above cash for the risk they took. They averaged 23.6% and 23.5% a year, with swings (volatility) of about 13.8% and 13.7%. Minimum variance was the steadiest mix, with swings of about 13.6%.

Built (25 + 9 + 11 words):

> With hindsight, Maximum Sharpe earned the most above cash for the risk it took: 23.6% a year on average, with swings (volatility) of about 13.8%. Inverse volatility came close, within 0.01 in Sharpe ratio. Minimum variance was the steadiest mix, with swings of about 13.6%.

### N2. Tied with one other, which is also the steadiest

Case: JPM, KO, MSFT; 27 Nov 2020 to 25 Nov 2022; risk-free rate 10.00%; max weight 60%; sample covariance; methods ticked: all five. Form A9.

Current (18 + 15 + 12 words):

> With hindsight, Minimum variance and Maximum Sharpe tied for the most above cash for the risk they took. They averaged 12.9% and 12.9% a year, with swings (volatility) of about 16.6% and 16.7%. Minimum variance was also the steadiest mix, with swings of about 16.6%.

Built (25 + 9 + 11 words):

> With hindsight, Maximum Sharpe earned the most above cash for the risk it took: 12.9% a year on average, with swings (volatility) of about 16.7%. Minimum variance came close, within 0.01 in Sharpe ratio. It was also the steadiest mix, with swings of about 16.6%.

### N3. Tied with one other, both the steadiest

Case: PG, UNH, XOM; 27 Nov 2023 to 27 Nov 2024; risk-free rate 4.15%; max weight 45%; sample covariance; methods ticked: all five. Form A10.

Current (18 + 15 + 6 words):

> With hindsight, Minimum variance and Maximum Sharpe tied for the most above cash for the risk they took. They averaged 18.6% and 18.7% a year, with swings (volatility) of about 11.6% and 11.6%. They were also the steadiest mixes.

Built (25 + 9 + 15 words):

> With hindsight, Maximum Sharpe earned the most above cash for the risk it took: 18.7% a year on average, with swings (volatility) of about 11.6%. Minimum variance came close, within 0.01 in Sharpe ratio. Minimum variance and Maximum Sharpe were also the steadiest mixes, with swings of about 11.6%.

### N4. Tied with a portfolio that two other methods share

Case: AAPL, KO; 27 Nov 2024 to 26 Nov 2025; risk-free rate 10.00%; max weight 100%; sample covariance; methods ticked: all five. Risk parity and Inverse volatility share one portfolio (with two assets they always do), 0.95 points away from Maximum Sharpe's in each weight. Form A11.

Current (20 + 12 words):

> With hindsight, Maximum Sharpe, Risk parity and Inverse volatility tied for the most above cash for the risk they took. Minimum variance was the steadiest mix, with swings (volatility) of about 16.3%.

Built (25 + 16 + 11 words):

> With hindsight, Maximum Sharpe earned the most above cash for the risk it took: 18.9% a year on average, with swings (volatility) of about 17.1%. The portfolio shared by Risk parity and Inverse volatility came close, within 0.01 in Sharpe ratio. Minimum variance was the steadiest mix, with swings of about 16.3%.

### N5. Several tied, one of them on Maximum Sharpe's weights (a mix)

Case: HD, JPM, PG, WMT; 27 Nov 2018 to 27 Nov 2023; risk-free rate 4.15%; max weight 26%; sample covariance; methods ticked: all five. Minimum variance lands on Maximum Sharpe's weights; Equal weight, Risk parity and Inverse volatility have other weights and print the same Sharpe ratio, 0.57. Form A12.

Current (24 + 18 words):

> With hindsight, Equal weight, Minimum variance, Maximum Sharpe, Risk parity and Inverse volatility tied for the most above cash for the risk they took. Minimum variance, Maximum Sharpe and Inverse volatility were also the steadiest mixes, with swings (volatility) of about 19.8%.

Built (21 + 14 + 18 words; the shared label makes the sentence with figures too long, so the claim stands alone):

> With hindsight, the portfolio shared by Minimum variance and Maximum Sharpe earned the most above cash for the risk it took. Equal weight, Risk parity and Inverse volatility came close, within 0.01 in Sharpe ratio. Minimum variance, Maximum Sharpe and Inverse volatility were also the steadiest mixes, with swings (volatility) of about 19.8%.

### N6. The review's sentence: four tied, two of them on Maximum Sharpe's weights (a mix)

Case: AAPL, HD, JNJ, KO, UNH; 27 Nov 2023 to 27 Nov 2026; risk-free rate 4.15%; max weight 21%; sample covariance; methods ticked: all five. Minimum variance and Inverse volatility land on Maximum Sharpe's weights (the cap sets most of them); Risk parity is 0.17 points away and prints the same Sharpe ratio, 0.88. Form A13. Today's first sentence is word for word the one the review quoted.

Current (22 + 12 words):

> With hindsight, Minimum variance, Maximum Sharpe, Risk parity and Inverse volatility tied for the most above cash for the risk they took. They were also the steadiest mixes, with swings (volatility) of about 13.9%.

Built (23 + 9 + 20 words):

> With hindsight, the portfolio shared by Minimum variance, Maximum Sharpe and Inverse volatility earned the most above cash for the risk it took. Risk parity came close, within 0.01 in Sharpe ratio. Minimum variance, Maximum Sharpe, Risk parity and Inverse volatility were also the steadiest mixes, with swings (volatility) of about 13.9%.

The review's own case (MSFT, KO, BTC-USD, SPY, 10 years, cap 40%) was downloaded again from Yahoo Finance for this document: 5 Dec 2016 to 2 Dec 2026, 2,512 prices. With it nothing ties today: Sharpe ratios 1.10, 0.83, 1.14, 1.02 and 0.99 at 4.15%, and no tie either with the Ledoit-Wolf covariance or at 0%, 5% or 10%. Its answer is the main form and does not change: "With hindsight, Maximum Sharpe earned the most above cash for the risk it took: 31.8% a year on average, with swings (volatility) of about 24.3%. Minimum variance was the steadiest mix, with swings of about 16.5%." The review's figures could not be reproduced (other dates or settings, or prices revised since); N6 has the same shape and the same sentence on the saved data, and the review's check ("no 'tied' for portfolios whose weights differ") is met by every answer in the sweep.

### N7. Some methods ticked: the claim alone

Case: as N1 (AAPL, JNJ, KO; 27 Nov 2023 to 27 Nov 2026; 4.15%; max weight 45%); methods ticked: Maximum Sharpe, Inverse volatility. With "Equal weight, Maximum Sharpe, Inverse volatility" ticked the text is the same with "3 methods".

Current (24 + 15 + 12 words):

> Looking back at the 2 methods you selected, Maximum Sharpe and Inverse volatility tied for the most above cash for the risk they took. They averaged 23.6% and 23.5% a year, with swings (volatility) of about 13.8% and 13.7%. Inverse volatility was also the steadiest mix, with swings of about 13.7%.

Built (20 + 9 + 12 words):

> Looking back at the 2 methods you selected, Maximum Sharpe earned the most above cash for the risk it took. Inverse volatility came close, within 0.01 in Sharpe ratio. It was also the steadiest mix, with swings (volatility) of about 13.7%.

### N8. All five ticked, one without a result

Case: as N1; methods ticked: all five. Without a result, as if the solver had found no answer: Equal weight.

Current (8 + 18 + 15 + 11 words):

> Of the 5 methods, 4 could be computed. Looking back, Maximum Sharpe and Inverse volatility tied for the most above cash for the risk they took. They averaged 23.6% and 23.5% a year, with swings (volatility) of about 13.8% and 13.7%. Minimum variance was the steadiest mix, with swings of about 13.6%.

Built (8 + 25 + 9 + 11 words):

> Of the 5 methods, 4 could be computed. Looking back, Maximum Sharpe earned the most above cash for the risk it took: 23.6% a year on average, with swings (volatility) of about 13.8%. Inverse volatility came close, within 0.01 in Sharpe ratio. Minimum variance was the steadiest mix, with swings of about 13.6%.

With Equal weight, Maximum Sharpe and Inverse volatility ticked and Equal weight without a result, the same shape (10 + 25 + 9 + 11 words):

> Of the 3 methods you selected, 2 could be computed. Looking back, Maximum Sharpe earned the most above cash for the risk it took: 23.6% a year on average, with swings (volatility) of about 13.8%. Inverse volatility came close, within 0.01 in Sharpe ratio. It was also the steadiest mix, with swings of about 13.7%.

### N9. A mix, one method without a result

Case: as N5 (HD, JPM, PG, WMT; 27 Nov 2018 to 27 Nov 2023; 4.15%; max weight 26%); methods ticked: all five. Without a result, as if the solver had found no answer: Equal weight.

Current (8 + 22 + 18 words):

> Of the 5 methods, 4 could be computed. Looking back, Minimum variance, Maximum Sharpe, Risk parity and Inverse volatility tied for the most above cash for the risk they took. Minimum variance, Maximum Sharpe and Inverse volatility were also the steadiest mixes, with swings (volatility) of about 19.8%.

Built (8 + 21 + 12 + 18 words):

> Of the 5 methods, 4 could be computed. Looking back, the portfolio shared by Minimum variance and Maximum Sharpe earned the most above cash for the risk it took. Risk parity and Inverse volatility came close, within 0.01 in Sharpe ratio. Minimum variance, Maximum Sharpe and Inverse volatility were also the steadiest mixes, with swings (volatility) of about 19.8%.

### N10. A mix with some ticked: over 25 words

Case: as N6 (AAPL, HD, JNJ, KO, UNH; 27 Nov 2023 to 27 Nov 2026; 4.15%; max weight 21%); methods ticked: Minimum variance, Maximum Sharpe, Risk parity.

Current (26 + 12 words):

> Looking back at the 3 methods you selected, Minimum variance, Maximum Sharpe and Risk parity tied for the most above cash for the risk they took. They were also the steadiest mixes, with swings (volatility) of about 13.9%.

Built (27 + 9 + 18 words):

> Looking back at the 3 methods you selected, the portfolio shared by Minimum variance and Maximum Sharpe earned the most above cash for the risk it took. Risk parity came close, within 0.01 in Sharpe ratio. Minimum variance, Maximum Sharpe and Risk parity were also the steadiest mixes, with swings (volatility) of about 13.9%.

The first sentence has no shorter form left (the claim is already alone); this is the kind of overflow the 3 Dec document already accepts for "Looking back at the N methods you selected" with several names.

## Forms that do not change

### U1. Maximum Sharpe not ticked: the tie stays

Case: as N5 (HD, JPM, PG, WMT; 27 Nov 2018 to 27 Nov 2023; 4.15%; max weight 26%); methods ticked: Equal weight, Minimum variance, Risk parity, Inverse volatility.

Current and built (28 + 16 words):

> Looking back at the 4 methods you selected, Equal weight, Minimum variance, Risk parity and Inverse volatility tied for the most above cash for the risk they took. Minimum variance and Inverse volatility were also the steadiest mixes, with swings (volatility) of about 19.8%.

### U2. Maximum Sharpe without a result: the tie stays

Case: as N5; methods ticked: all five. Without a result, as if the solver had found no answer: Maximum Sharpe.

Current and built (8 + 22 + 16 words):

> Of the 5 methods, 4 could be computed. Looking back, Equal weight, Minimum variance, Risk parity and Inverse volatility tied for the most above cash for the risk they took. Minimum variance and Inverse volatility were also the steadiest mixes, with swings (volatility) of about 19.8%.

### U3. A true tie: the methods share Maximum Sharpe's weights

Case: AAPL, MSFT, PG, UNH, WMT; 27 Nov 2023 to 26 Nov 2025; risk-free rate 10.00%; max weight 21%; sample covariance; methods ticked: all five. Inverse volatility lands on Maximum Sharpe's weights; nothing else prints its Sharpe ratio. Form A5.

Current and built (21 + 11 + 11 words):

> With hindsight, the portfolio shared by Maximum Sharpe and Inverse volatility earned the most above cash for the risk it took. It averaged 14.9% a year, with swings (volatility) of about 14.4%. Minimum variance was the steadiest mix, with swings of about 14.3%.

### U4. A true tie that is also the steadiest

Case: JNJ, JPM, PG, UNH, WMT; 27 Nov 2024 to 26 Nov 2025; risk-free rate 4.15%; max weight 21%; sample covariance; methods ticked: all five. Form A15.

Current and built (23 + 22 + 6 words):

> With hindsight, Minimum variance, Maximum Sharpe, Risk parity and Inverse volatility land on the same portfolio here, because the cap sets the weights. It earned the most above cash for the risk it took: 6.5% a year on average, with swings (volatility) of about 15.2%. It was also the steadiest mix.

### Every other form

Unchanged, because the rule sits only where two or more portfolios tie for the best Sharpe ratio: the main form and its variants without a tie (A1 to A7, A14, A16), "nothing above cash" and "no allowed mix beat cash" (B1 to B4: there is no best, so no tie), the same-portfolio forms (C1 to C4), one method, a single asset and nothing to show (D, E, F). The sweep confirms it: no answer outside the six tie cases changed.

## Sweep

Method: the 20 cases of `docs/answer-forms.md` that come from the saved prices (A1, A5 to A13, A15, A16, B1 to B3, C1, C3, C4, E1, E3) and the review's case (downloaded, 4.15%, cap 40%); for each, every selection of methods (31) and every set of methods without a result (32), 992 answers per case, 20,832 in all, each written by the function before the change and by the proposed one. After the build, the six tie cases (where every change lies) were swept again with the built function against the one before (5,952 answers): the same 516 answers change, with the same counts per case, 210 with three sentences and 306 with four, the same longest sentence (29 words) and the same 32 over 25 words; the answers over 25 words in those six cases go from 86 to 64, the same fall of 22 as below. The new wording makes the "came close" sentence one word longer than proposed; it is at most 16 words, so no sentence crosses 25 words because of it.

- **Answers that change: 516 (2.5%),** all in the six cases with a tie that includes Maximum Sharpe (A8 64, A9 64, A10 64, A11 112, A12 148, A13 64). None elsewhere.
- **Sentences:** 210 of them have three sentences, 306 four (with the "could be computed" sentence). No answer has more than four.
- **Longest sentence among the changed answers: 29 words** ("Looking back at the 4 methods you selected, the portfolio shared by Minimum variance, Maximum Sharpe and Inverse volatility earned the most above cash for the risk it took."). 32 of the 516 have a sentence over 25 words, all "Looking back at the N methods you selected" with a shared-portfolio label. Over all 20,832 answers, those with a sentence over 25 words go from 387 today to 365; the longest sentence anywhere stays 31 words, in a form the rule does not touch (B, "no allowed mix beat cash").
- **"Tied" with Maximum Sharpe:** 0 of the built answers name Maximum Sharpe in a "tied" sentence.
- **Figures:** every percentage in the built answers is a formatted return or volatility of a result, or the rate; the only other number is "0.01", from the constant.
- **Maximum Sharpe is the highest:** in every answer where the rule applies, no tied method has a higher Sharpe ratio than Maximum Sharpe's (largest excess 0.0), so "earned the most" holds on the unrounded values too.

## How it is built

- **`src/optimizer/narrative.py`:** one template, `CAME_CLOSE = "{close} came close, within {margin} in Sharpe ratio."`, and `IT = "it"`. One branch before today's tie wording: if Maximum Sharpe's portfolio is among `tied` and `tied` has more than one portfolio, the best is `label(leader)` with its figures, `close` is `named(the other tied portfolios)`, `margin` is `format_sharpe(10 ** -SHARPE_DECIMALS)`, and the plans are `[BEST, CAME_CLOSE, end]` then `[BEST_CLAIM, CAME_CLOSE, end with "swings (volatility)"]`. No new tolerance: "the same weights" is `distinct_portfolios`, as today. The module docstring's fourth rule gains the exception: when Maximum Sharpe is among the tied, it is named alone, since it has the highest ratio by construction.
- **`tests/test_narrative.py`:** the pinned tie answers that include Maximum Sharpe are rewritten to the approved texts, and the tie wording without Maximum Sharpe keeps its own tests; N1 to N10 and U1 to U4 are pinned word for word with their word counts (`TIE_FORMS`); also tested: no "tied" sentence names Maximum Sharpe in the selection-and-failure sweep; the close methods are exactly the tied methods whose weights differ from Maximum Sharpe's; methods on Maximum Sharpe's weights are never "close"; with Maximum Sharpe not ticked or without a result the tie wording stays; "0.01" follows `SHARPE_DECIMALS`.
- **`docs/methodology.md`:** the line "Methods whose Sharpe ratio shows the same at two decimals ... are named together as tied" gains the exception: Maximum Sharpe has the highest Sharpe ratio by construction, so when it is among the tied it is named alone, and the others are said to have come close, within 0.01 in Sharpe ratio. The page also opens with "Last reviewed on 4 Dec 2026." (N17).
- **`tests/test_example_figures.py`:** the example on 5 years (case A1) has no tie, and none of its 992 answers in the sweep changed, so its pinned answers stay as they are: the file is unchanged and passes.

## Recommendation and questions for the owner (answered on 4 Dec)

Recommendation (approved): approve the rule as above, with the figures kept in the first sentence where it fits in 25 words (N1 to N4, N8, N9) and the claim alone otherwise (N5 to N7, N10).

1. **Figures in the first sentence.** Your model has the claim alone ("With hindsight, Maximum Sharpe earned the most above cash for the risk it took."). Recommended: keep Maximum Sharpe's figures when the sentence fits in 25 words, as in the main form, so the answer reads the same as when nothing ties. Alternative: always the claim alone, which is shorter but loses the figures in N1 to N4, N8 and N9.
2. **A mix (N5, N6, N9, N10).** Recommended: name Maximum Sharpe's portfolio as the package names shared portfolios everywhere else, "the portfolio shared by Minimum variance and Maximum Sharpe". Alternative, closer to "Maximum Sharpe alone": "Maximum Sharpe earned the most ..." and leave the methods on its weights unnamed in that sentence. It is shorter, but the table shows those methods with the same figures, and the steadiest sentence may name them again.
3. **"Within 0.01" as a fixed figure** (the table's step) rather than the actual gap, which would mostly print "0.00". Recommended: fixed.
4. **"Its Sharpe".** Your model's wording is kept. "Its Sharpe ratio" is two words longer and matches the table's label; your call. *Answer: changed, since "its" can read as the method's own ratio; every form says "... came close, within 0.01 in Sharpe ratio."*
5. **The steadiest after the close methods.** Recommended: "It was also the steadiest mix" / "They were also the steadiest mixes" only when the steadiest are exactly the close methods just named (N2, N7); otherwise the names in full (N3, N5, N6), since "they" would point to the close methods only.
6. **Lost figures of the second portfolio.** Today two tied portfolios each get their figures (N1: 23.6% and 23.5%, 13.8% and 13.7%). The proposal gives only Maximum Sharpe's; the close one is in the table. Recommended: accept.
