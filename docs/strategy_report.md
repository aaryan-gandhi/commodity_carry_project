# Commodity Carry and Roll Yield
### Evidence from a volatility-targeted cross-sectional futures portfolio, 2005–2026

FINMA Markets Capstone · Aaryan Gandhi, Serena Chui, Cathy Zou · Mentor: Richard Howes

**Core research question:** Does the shape of the futures curve tell us which commodities will outperform, and is that because investors are paid a risk premium for holding scarce commodities?

**Investment thesis:** A futures price is partly a forecast and partly a discount that hedgers accept to offload price risk. That discount (a risk premium) should be largest where inventories are tight, which is exactly where curves are most backwardated. A portfolio that is long the most backwardated commodities and short the most contango'd ones should collect the premium while netting out the general direction of commodity prices.

---

## 1. Executive summary

We built and tested a rules-based carry strategy across 12 commodity futures from April 2005 to September 2026. Every month it ranks the commodities by how steeply their futures curve slopes, buys the three most backwardated, shorts the three most in contango, sizes each position by its volatility and scales the whole book to 10% annual volatility. All parameters were written down before we ran a single backtest.

**The answer is "yes, then no".**

- **2005–2013: carry worked.** +10.0% a year at 9.9% volatility, a Sharpe ratio of 1.0 and a worst drawdown of only 9%. This matches the academic evidence the thesis rests on.
- **2014–2026: it stopped working.** −3.8% a year, Sharpe −0.3. A slide from August 2013 to February 2022 cost 55% from peak.
- **Full period, after costs:** +1.8% a year at 11.2% volatility, Sharpe 0.16. Before costs, +3.2% and Sharpe 0.29. Neither is statistically different from zero (t = 0.7 and 1.3).

**Where the money came from (H2).** The "escalator" itself paid: if every curve had kept its shape, the portfolio would have earned about 11.8% a year from carry alone. Price moves took back about 8.4% of that. Futures curves turned out to be mostly a *forecast* in this sample: commodities in backwardation tended to fall back in price, roughly as the curve predicted. Only a small, statistically weak premium was left over (regression coefficient 0.1–0.2, where 0 would mean "pure forecast" and 1 "pure premium").

**When it paid (H4).** Carry earned money when markets were already volatile going in (Sharpe 0.9) and lost money in calm markets (Sharpe −0.4), when shocks arrived unannounced. The worst month, March 2020 (−20%), started from a calm market: the book was long Brent, heating oil and sugar when COVID cut oil demand.

**What held up.** Carry protected capital in the 2008 crash (+4% while long-only commodities fell 30%) and had almost no correlation with commodity markets (0.11) or with trend-following (0.17).

**Decision: do not deploy carry as a standalone strategy in this form.** The economic logic is sound and the pre-2014 evidence is strong, but the premium has not survived after costs in the last decade. The right next step is to treat carry as one *component* signal alongside trend and inventory data, and to monitor whether the premium returns.

---

## 2. Investment thesis

### 2.1 The futures curve

A futures contract is an agreement to buy or sell a commodity at a fixed price on a future date. Each commodity trades many contracts, one per delivery month. Lined up, their prices form the **futures curve** (figure 1).

![Futures curve examples](../output/figures/fig01_curve_examples.png)

- **Backwardation:** later deliveries are cheaper than near ones. Brent in June 2022, when the war in Ukraine made oil scarce, is an example.
- **Contango:** later deliveries are dearer. WTI in April 2020, when storage at Cushing was full, is an extreme example.

### 2.2 Why the curve has a shape: cost of carry

No-arbitrage links the futures price to the spot price:

`F = S × e^((r + u − y) × T)`

- `r` = interest rate (cash tied up in the commodity)
- `u` = storage and insurance
- `y` = **convenience yield**: the value of having the physical commodity *now*. A refinery with low crude stocks values an extra barrel today because it keeps the plant running.

When inventories are plentiful, `y` is small and storage costs dominate, so the curve slopes up (contango). When inventories are scarce, `y` is large and the curve slopes down (backwardation).

### 2.3 Roll yield: the escalator

An investor who holds a futures contract never takes delivery. As time passes, the contract they hold becomes the near contract. If the curve keeps its shape, its price drifts towards the near-contract price:

- in backwardation the drift is **up** (a gain even if spot is flat);
- in contango it is **down** (a loss even if spot is flat).

We measure this as **annualised roll yield (carry)**:

`carry = (F1 / F2 − 1) × 365 / days between the two expiries`

Annualising matters: a 2% gap between contracts one month apart (crude) is a much steeper curve than the same gap three months apart (corn).

**The roll yield is not free money.** If futures prices were perfect forecasts, a backwardated curve would simply mean the market expects the spot price to fall, and that fall would cancel the roll gain. Carry only makes money to the extent that futures contain a *risk premium* on top of the forecast. Testing that is the point of the project.

### 2.4 Why a risk premium should exist

| Mechanism | Why it would pay the carry investor |
|---|---|
| Hedging pressure (Keynes, "normal backwardation") | Producers such as miners, farmers and drillers must hedge, so they sell futures and accept a discount to do it. The speculator on the other side is selling insurance and earns the discount. Consumers hedge too, but it matters less to them: a gold miner with debt *must* lock in a price; a jeweller can wait. |
| Theory of storage (Kaldor, Working, Brennan) | Backwardation means low inventories. With no buffer, supply shocks move prices sharply, so holding the long position is genuinely riskier and should earn more. |
| Segmentation | Hedgers trade for commercial reasons, not to maximise return, which leaves premia for investors willing to bear the risk. |

### 2.5 The sceptical case

| Counterargument | Why it matters |
|---|---|
| Carry is well known | CTAs and commodity funds run it, which may have competed the premium away. |
| Curves change regime | Shale oil, new storage capacity and the 2014–16 oil glut may have changed how energy curves behave. |
| Spot moves dominate | A falling spot price can overwhelm any roll yield, as in March 2020. |
| Backtests can manufacture carry | Using Bloomberg's continuous "generic" prices naively books roll gaps as profit (section 4.3). |
| Costs | Rolling six positions monthly is not free. |

The credibility of the project comes from treating these as research questions, not disclaimers.

### 2.6 Hypotheses (fixed before results)

| # | Hypothesis | What the thesis predicts |
|---|---|---|
| H1 | The carry portfolio earns a positive return after costs | Longs collect the premium, shorts avoid paying it |
| H2 | Returns come mainly from roll, not spot | The premium is earned through the curve |
| H3 | A wider carry gap between longs and shorts predicts higher returns | More scarcity means a bigger premium |
| H4 | Losses cluster in high-volatility regimes | A risk premium compensates for crash risk |

---

## 3. Market universe

| Sector | Commodity | Root | Role |
|---|---|---|---|
| Energy | WTI crude | CL | US benchmark; delivery at Cushing makes the front of the curve sensitive to local storage |
| Energy | Brent crude | CO | Global benchmark; cross-check on WTI |
| Energy | Natural gas | NG | Most volatile; strongly seasonal storage economics |
| Energy | Heating oil | HO | Refined product; winter demand |
| Precious metals | Gold | GC | Cheap to store, rarely scarce: its curve tracks interest rates (figure 12) |
| Precious metals | Silver | SI | Part industrial, part monetary |
| Base metals | Copper | HG | Industrial cycle, electrification |
| Agriculture | Corn | C | Storable grain, harvest cycle |
| Agriculture | Wheat | W | Weather and geopolitical supply |
| Agriculture | Soybeans | S | Seasonal export and crush demand |
| Agriculture | Sugar #11 | SB | Global soft commodity, four contracts a year |
| Agriculture | Coffee "C" | KC | Concentrated producers (Brazil, Vietnam) |

The sample, January 2005 to September 2026, contains the 2008 crisis, the 2014–16 oil collapse, negative WTI in April 2020 and the 2022 energy shock. These were chosen as stress tests *before* results, not picked afterwards.

![Gold contango vs rates](../output/figures/fig12_gold_contango_vs_rates.png)

Figure 12 shows why universe composition matters. Gold's contango is almost exactly the US interest rate: about 0% from 2009 to 2015 and about 5.5% in 2023–24. Gold is cheap to store and nobody urgently needs a bar today, so its curve reflects financing costs, not scarcity. As a result gold almost never ranks as "high carry". It was never backwardated at a month-end in our sample.

---

## 4. Data and methodology

### 4.1 Data

| Input | Source | Use |
|---|---|---|
| 1st, 2nd and 3rd generic futures prices, daily | Bloomberg `PX_LAST`, e.g. `CL1 Comdty` | Signal and returns |
| Last tradeable dates | Bloomberg `LAST_TRADEABLE_DT` (Sep 2026 snapshot) | Validating the expiry calendar |
| Contract cycles and expiry rules | Exchange rules (CME, ICE) | Days between contracts, roll dates |

All 12 series run from 3 Jan 2005 to 9 Sep 2026 (5,601 trading days). Single-day gaps from differing exchange holidays were forward-filled; longer gaps were left missing (e.g. US Thanksgiving for coffee and sugar in 2005–07).

**A data error we caught.** The raw natural-gas file had 132 rows of Brent prices pasted onto its end, carrying the same March–September 2026 dates as the real gas data. After merging, "natural gas" jumped between $3 and $100 on alternate days. We found it because the first backtest ran at 24% volatility against a 10% target. The rows were removed and the panels rebuilt (decisions log #8).

### 4.2 Days between contracts (step 15)

The first version assumed 30 days between contracts for every energy and metal commodity and 60 for every agricultural one. That is wrong for a third of the universe:

| Commodity | Old assumption | Actual (median) | Range |
|---|---|---|---|
| Gold | 30 | 61 | 59–62 |
| Silver, copper | 30 | 62 | 61–91 |
| Sugar | 60 | 61 | 61–152 |
| Soybeans | 60 | 61 | 31–61 |

Because the strategy *ranks* commodities, a denominator that is twice too small makes gold's and silver's carry look twice as extreme and pushes them into the top or bottom three. We replaced the assumption with an exchange calendar. It reproduces all 36 Bloomberg last-trade dates to within three days.

### 4.3 Turning generic prices into real returns

Bloomberg's `CL2` is not one contract. It is "whatever the second contract is today", and it switches silently when the front contract expires. A naive daily % change across that switch books the price gap between two different contracts as profit or loss. Nobody holding a contract earns that gap.

On each roll day we therefore compute the return of the contract actually held: today's `gen1` (which was yesterday's `gen2`) divided by yesterday's `gen2`. The size of the difference:

| Commodity | Raw generic series | What a holder actually earned |
|---|---|---|
| Natural gas | about −3% a year | about −34% a year |
| Wheat | about +4% a year | about −7% a year |
| Corn | about +4% a year | about −2% a year |

![Carry vs return by commodity](../output/figures/fig02_carry_vs_return_by_commodity.png)

Figure 2 is the clearest single picture of carry. Holding natural gas lost about a third of its value every year while its price went roughly nowhere, almost all of it from rolling down a contango curve. Commodities whose curves were more often backwardated (soybeans, sugar) earned positive carry on top of their price change.

### 4.4 Signal construction

At each month-end:

1. Compute annualised carry from the 1st and 2nd contracts, using actual days between expiries.
2. Rank all 12 commodities.
3. +1 for the top three, −1 for the bottom three, 0 for the middle six.
4. Apply the positions **from the next trading day** to the next month-end.

**Look-ahead guard:** weights decided with data up to the close of day *t* are applied only to returns from day *t + 1*. Everything the signal uses (prices, carry, volatility, seasonal averages) is computed from data available at *t*.

Ranking rather than using carry's size directly also matters. Carry has extreme outliers near expiry: WTI's annualised carry was about −3,500% on 20 April 2020. A ranking only asks which commodities are most backwardated *relative to the others*, so one extreme number cannot dominate the portfolio.

---

## 5. Trade architecture

| Feature | Rule | Why |
|---|---|---|
| Rebalance | Monthly, last trading day | Inventories and curve shapes change over weeks; trading more often mostly adds cost |
| Long book | Top 3 carry | Most backwardated: where the premium should be largest |
| Short book | Bottom 3 carry | Most contango'd: smallest or negative premium |
| Weighting | Inverse 60-day volatility within each leg; each leg 50% of capital | Natural gas moves 3–5× more than gold; equal dollars would make this a natural-gas strategy |
| Market neutrality | Long gross = short gross | Nets out the general direction of commodity prices. Measured beta to the long-only basket: 0.07 |
| Volatility target | 10% a year, from the trailing covariance of the positions just chosen | Constant risk through time. "Ex-ante" because the names change every month |
| Leverage cap | 2× gross | Prevents levering up in calm markets. Never binding in practice (average gross 0.94×) |
| Contract held | 2nd generic | Avoids the delivery month (section 7.4) |
| Costs | 3–10 bps per commodity on rebalancing turnover **and** on every roll | Deliberately conservative: drag of 1.4% a year, 0.85% of it from rolls |

---

## 6. Results

### 6.1 Headline performance

| Metric | Carry (after costs) | Carry (before costs) | Equal-weight long-only | Trend (12-month momentum) |
|---|---|---|---|---|
| Annual return | 1.8% | 3.2% | 3.5% | 4.2% |
| Annual volatility | 11.2% | 11.2% | 17.4% | 11.5% |
| Sharpe ratio | 0.16 | 0.29 | 0.20 | 0.37 |
| Sortino ratio | 0.22 | 0.40 | 0.29 | 0.56 |
| Max drawdown | −54.9% | −49.4% | −72.7% | −33.3% |
| Calmar ratio | 0.02 | 0.05 | 0.03 | 0.11 |
| Positive months | 56% | 57% | 52% | 57% |
| Skew | −1.07 | −1.06 | −0.33 | 0.08 |
| Excess kurtosis | 6.1 | 6.1 | 1.8 | 1.1 |
| Worst month | −19.9% | −19.8% | −21.7% | −10.6% |
| t-stat of mean | 0.71 | 1.27 | 0.83 | 1.74 |

Sharpe ratios use no risk-free rate, because futures returns are already excess returns: a futures position needs only margin, and that margin earns interest separately.

![Equity curves](../output/figures/fig03_equity_curves.png)

![Drawdowns](../output/figures/fig04_drawdowns.png)

**Negative skew is the signature of a risk premium.** Carry made small, steady gains most months (56% positive) and took occasional large hits: −20% in March 2020, −11% in November 2018, −10% in May 2019. That is the return profile of selling insurance.

### 6.2 Did carry earn a premium? (H1)

**Not after costs, over the full period.** The point estimate is positive (+1.8% a year), but a t-statistic of 0.7 means we cannot distinguish it from zero. Before costs the t-statistic is 1.3, still short of conventional significance. **H1 is not supported over the full sample.** It is strongly supported before 2014.

| Period | Annual return | Sharpe | Max drawdown |
|---|---|---|---|
| 2005–2009 | 10.9% | 1.17 | −9% |
| 2010–2014 | 1.8% | 0.15 | −27% |
| 2015–2019 | 0.3% | 0.03 | −21% |
| 2020–2026 | −3.4% | −0.28 | −36% |
| **Pre-2014** | **10.0%** | **1.01** | **−9%** |
| **Post-2014** | **−3.8%** | **−0.32** | **−55%** |

![Rolling Sharpe](../output/figures/fig05_rolling_sharpe.png)

### 6.3 Where the return came from (H2)

We split every month's return into two parts:

- **carry part:** what the position would have earned if the curve had kept its shape (the escalator);
- **price part:** everything else (the whole curve moving up or down).

![Return decomposition](../output/figures/fig06_return_decomposition.png)

| Component (portfolio, before costs) | Per year |
|---|---|
| Carry part | +11.8% |
| Price part | −8.4% |
| **Total** | **+3.4%** |

The escalator paid steadily throughout, *including after 2014* (the blue line never turns down). What changed after 2014 is the price part: commodities we were long because they were backwardated then tended to fall in price, roughly as their curves predicted.

This is not because curves stopped backwardating. Across the 12 commodities, the share of month-ends in backwardation *rose* from 18% before 2014 to 29% after, and for WTI from 16% to 54%. The signal still found plenty of steep curves; what disappeared was the reward for holding them. Possible reasons, which this project cannot separate, include more capital running the same trade (crowding), the 2014–16 and 2020 oil collapses landing on long-backwardation positions, and better-informed curves since commodity markets became more financialised.

A pooled regression across all commodities and months confirms this. It regresses next month's return (relative to the cross-sectional average) on carry (relative to the cross-sectional average):

| Carry measure | Coefficient | t-stat | 95% interval |
|---|---|---|---|
| Held contract (2nd vs 3rd) | 0.11 | 0.60 | −0.26 to 0.49 |
| Signal (1st vs 2nd) | 0.19 | 1.29 | −0.10 to 0.47 |

A coefficient of 0 would mean curves are pure forecasts; 1 would mean they are pure premium. **H2 is partly supported.** Carry was earned, but price moves offset most of it. Futures curves in 2005–2026 were mainly a forecast with a small, statistically weak premium on top.

### 6.4 Does a steeper carry gap pay more? (H3)

| Carry gap between longs and shorts | Average gap | Next-month return (annualised) | Sharpe |
|---|---|---|---|
| Narrow third | 21% | −0.1% | −0.01 |
| Middle third | 33% | +3.7% | 0.27 |
| Wide third | 67% | +1.9% | 0.22 |

![Carry spread terciles](../output/figures/fig07_carry_spread_terciles.png)

The relationship is not monotonic, and a regression of next-month return on the gap has a t-statistic of 0.2. **H3 is not supported.** Very wide gaps often come from one commodity in extreme contango near expiry (e.g. WTI in April 2020), which is a sign of distress rather than a bigger premium.

### 6.5 When does carry lose money? (H4)

| Regime at the start of the month | Carry: annual return | Carry: Sharpe | Carry: worst month | Long-only: Sharpe |
|---|---|---|---|---|
| High volatility | +8.4% | 0.92 | −6.0% | 0.56 |
| Low volatility | −4.7% | −0.37 | −19.9% | −0.26 |

![Volatility regimes](../output/figures/fig08_vol_regimes.png)

**H4 as stated is rejected, and the reverse result is more interesting.** Carry was paid when risk was *visible* (insurance is expensive when everyone can see the danger) and lost when markets were calm and a shock arrived unannounced. March 2020 began in a low-volatility regime. This fits the insurance analogy better than our original hypothesis did: an insurer's worst losses come from the disaster nobody priced.

### 6.6 What drove the result

![Contribution by commodity](../output/figures/fig10_contribution_by_commodity.png)

| | Per year, before costs |
|---|---|
| Long leg | +2.3% |
| Short leg | +0.9% |
| Energy | +1.6% |
| Metals | +1.8% |
| Agriculture | −0.2% |

The best contributors were heating oil (+1.3% a year), Brent (+1.1%) and short wheat (+1.0%). The worst were WTI (−1.0%), mostly from short positions, and corn (−0.9%). Results are spread across names rather than coming from one commodity. Natural gas was short 66% of the time but netted only +0.2%: the shorts earned the contango, while the occasional long positions in gas lost it back.

---

## 7. Validation

### 7.1 Pre-specification

Universe, sample, signal, selection rule, rebalancing, volatility window, volatility target, leverage cap, held contract and cost levels were all fixed in the README on 19 October 2026, before any backtest ran. Every change since is in the decisions log.

### 7.2 Sensitivity: every variant, not just the best

| Variant | Annual return | Sharpe | Max drawdown | Sharpe from mid-2008 |
|---|---|---|---|---|
| **Base case** | **1.8%** | **0.16** | **−55%** | **−0.01** |
| Top 2 / bottom 2 | 1.7% | 0.15 | −55% | −0.06 |
| Top 4 / bottom 4 | 4.3% | 0.38 | −46% | 0.20 |
| 20-day vol lookback | 2.1% | 0.18 | −57% | −0.05 |
| 90-day vol lookback | 1.4% | 0.13 | −55% | −0.02 |
| Weekly rebalance | 3.6% | 0.35 | −33% | 0.11 |
| Equal weights | 0.8% | 0.08 | −56% | −0.11 |
| Exclude energy | 1.5% | 0.14 | −39% | 0.10 |
| Exclude agriculture | 3.2% | 0.30 | −55% | 0.08 |
| No volatility target | 3.3% | 0.27 | −51% | 0.12 |
| Signal from 2nd vs 3rd contract | 0.8% | 0.07 | −53% | 0.03 |
| Seasonally adjusted signal | 1.4% | 0.12 | −49% | 0.06 |
| Carry vs own 5-year average ("residual") | −0.9% | −0.08 | −58% | −0.16 |
| No trading costs | 3.2% | 0.29 | −49% | 0.11 |
| Double trading costs | 0.4% | 0.04 | −60% | −0.14 |
| Hold front contract | 1.8% | 0.16 | −51% | 0.01 |

![Sensitivity](../output/figures/fig09_sensitivity.png)

What this shows:

- **The result is directionally stable.** Fifteen of sixteen variants have a positive full-sample Sharpe, between 0.04 and 0.38. Nothing turns it into a strong strategy, and no single knob explains it.
- **Some variants look better (top 4/bottom 4, weekly).** We do *not* switch to them. Picking the best of sixteen after seeing results is exactly the data mining this project set out to avoid. They are reported as evidence that the base case is not unusually lucky or unlucky.
- **Seasonal adjustment did not help (0.12 vs 0.16).** Natural gas and heating oil curves do follow the calendar (figure 11). Removing that pattern removed some genuine information along with the noise.
- **The "residual" signal did worse (−0.08).** This tests the cost-of-carry idea in our v2 draft. The interest rate is the same for every commodity on a given day, so adding it cannot change a ranking. What remains is storage cost, which we estimated from each commodity's own five-year average carry instead of guessing. Ranking on "unusual" carry did worse than raw carry. The *structural* part, commodities that are always in contango and keep losing (natural gas), is real information that the residual throws away.

![Seasonality](../output/figures/fig11_seasonality.png)

### 7.3 Stress periods

| Episode | Carry return | Max drawdown in window | Long-only return | Long going in | Short going in |
|---|---|---|---|---|---|
| Oct–Dec 2008 (GFC) | +4.2% | −6.5% | −29.5% | WTI, silver, copper | Brent, natural gas, sugar |
| Mar–Apr 2020 (COVID, negative WTI) | −20.9% | −23.0% | −21.3% | Brent, heating oil, sugar | Natural gas, soybeans, coffee |
| Feb–Jun 2022 (Ukraine) | +6.2% | −7.5% | +14.3% | WTI, Brent, natural gas | Silver, wheat, soybeans |

- **2008:** market neutrality worked. Commodities crashed, carry made money.
- **2020:** a textbook carry crash. The book was long the most backwardated energy names when demand collapsed. Being market-neutral did not help because the longs were concentrated in one sector.
- **2022:** carry was long the scarce energy commodities and made money, but less than simply owning commodities.

### 7.4 April 2020 and negative WTI

| Date | WTI front (gen1) | WTI 2nd (held) | Our WTI weight |
|---|---|---|---|
| 17 Apr 2020 | $18.27 | $25.03 | −5.4% |
| 20 Apr 2020 | **−$37.63** | $20.43 | −5.4% |
| 21 Apr 2020 | $10.01 | $11.57 | −5.4% |

The strategy was *short* WTI that month (deep contango put it in the bottom three), so the collapse helped. More importantly, the contract we hold never went negative. A holder of the front contract lost about 306% of notional in a single day. Holding the second contract avoided the delivery-window dislocation entirely, though not the broader oil-price fall.

### 7.5 Correlations

| | Carry | Long-only | Trend |
|---|---|---|---|
| Carry | 1.00 | 0.11 | 0.17 |
| Long-only | 0.11 | 1.00 | 0.10 |
| Trend | 0.17 | 0.10 | 1.00 |

Carry is close to uncorrelated with both the commodity market and trend-following. A 50/50 mix of carry and trend has lower volatility (8.7%) and a smaller drawdown (−33%), but over the full period its Sharpe (0.30) does not beat trend alone (0.37), because carry lost money after 2014.

---

## 8. Risk discussion

| Risk | What we found | Mitigation |
|---|---|---|
| **Carry crash** | Real: −20% in March 2020, skew −1.1 | Sector caps (two of the three 2020 longs were energy); a crash-risk overlay using implied volatility |
| **Premium compression / crowding** | The strategy's Sharpe went from 1.0 to −0.3 after 2014. The escalator still paid; price moves started offsetting it | Monitor rolling Sharpe and the carry-vs-price decomposition live |
| **Structural change in energy** | The popular story is that shale pushed oil into permanent contango. Our data says the opposite: WTI was backwardated in 16% of month-ends before 2014 and 54% after. Backwardation became *more* common, but stopped paying | Pre/post-2014 reporting; monitor the carry-vs-price split rather than assuming a cause |
| **Seasonality** | Natural gas looks "scarce" every autumn (figure 11) | Tested a seasonal adjustment; it did not improve results |
| **Calm-market risk** | Losses concentrated in low-volatility months | A volatility target alone does not protect against unannounced shocks |
| **Delivery and negative prices** | gen1 holder lost ~306% on 20 Apr 2020 | Hold gen2; tested directly |
| **Data and roll artifacts** | Raw generic returns misstate holding returns by up to 30% a year; a copy-paste error corrupted natural gas | Roll-corrected returns; automated checks; decisions log |
| **Costs** | 1.4% a year drag; double costs push Sharpe to 0.04 | Conservative assumptions; execute rolls as calendar spreads |
| **Model risk** | Many plausible variants | Pre-specification, every variant reported |

---

## 9. Conclusion and monitoring

**What would have disproved the thesis?** Net returns concentrated in one sub-period, disappearing under modest cost increases, or driven by price moves rather than roll. All three happened to some degree: the edge is concentrated before 2014, double costs remove most of it, and price moves offset most of the carry earned.

**Recommendation.** The evidence suggests commodity carry has historical explanatory value but does not support deploying this baseline strategy on its own. The economic logic is intact: the escalator was real and paid steadily through the whole sample. But in the last decade futures curves have been a good enough forecast that the risk premium on top has been small and unreliable after costs.

**Next steps if this were continued:**

1. Use carry as one component in a multi-signal portfolio with trend (correlation 0.17) and, where available, inventory data (EIA Cushing stocks, USDA stocks-to-use), which the theory of storage says should sharpen the scarcity signal.
2. Add sector caps so the long book cannot be concentrated in energy, as it was in March 2020.
3. Pull BCOM and 3-month T-bill data from Bloomberg (steps 9 and 10) to complete the benchmark comparison and test gold's carry against rates directly.

**Live monitoring (if deployed):** rolling 36-month Sharpe against the backtest range; carry part vs price part each month; the carry gap between longs and shorts; realised vs target volatility; turnover and realised costs; drawdown against the historical worst.

---

## 10. One-paragraph pitch

A systematic cross-sectional carry strategy in commodity futures. Each month it ranks 12 commodities by the slope of their futures curve, buys the three most backwardated, shorts the three most in contango, weights by volatility and targets 10% risk. The return engine is the risk premium hedgers pay to offload price risk, which the theory of storage says is largest when inventories are tight. It is a harvesting strategy with no catalyst. Tested from 2005 to 2026 with every parameter fixed in advance, it earned a Sharpe of 1.0 until 2013 and lost money afterwards: the curve's "escalator" kept paying, but prices increasingly moved as the curve predicted. It would be proven wrong by exactly what we found after 2014. Carry is best kept as a diversifying component, not a standalone strategy.

---

## Appendix A: reproducing every number

```bash
python data/processed/data_loader.py   # raw CSVs -> panels
python src/clean_panels.py             # missing-data policy
python src/run_all.py                  # everything else (~30 s)
```

| Output | File |
|---|---|
| Expiry calendar vs Bloomberg | `output/tables/00_calendar_vs_bloomberg_expiries.csv` |
| Roll-date validation | `output/tables/00_calendar_roll_check.csv` |
| Days between contracts | `output/tables/01_days_between_contracts.csv` |
| Performance statistics | `output/tables/10_performance_stats.csv` |
| Monthly returns | `output/tables/11_monthly_returns.csv` |
| Weights at every rebalance | `output/tables/12_carry_weights_at_rebalance.csv` |
| Contribution by commodity | `output/tables/13_contribution_by_commodity.csv` |
| H2 decomposition and regression | `output/tables/20_…`, `21_…`, `22_…` |
| H3, H4 | `output/tables/23_…`, `24_…` |
| Sub-periods, sensitivity, stress | `output/tables/30_…` to `33_…` |

Code: `src/config.py` (every parameter, with reasons), `src/data.py` (calendar, roll-corrected returns), `src/carry_signal.py`, `src/portfolio.py`, `src/backtest.py`, `src/analysis.py`, `src/plots.py`.

## Appendix B: decisions log

See `docs/decisions_log.md`.

## References

- Keynes, J. M. (1930). *A Treatise on Money*.
- Kaldor, N. (1939). Speculation and economic stability. *Review of Economic Studies*.
- Working, H. (1949). The theory of price of storage. *American Economic Review*.
- Brennan, M. (1958). The supply of storage. *American Economic Review*.
- Fama, E. & French, K. (1987). Commodity futures prices: some evidence on forecast power, premiums, and the theory of storage. *Journal of Business*.
- Erb, C. & Harvey, C. (2006). The strategic and tactical value of commodity futures. *Financial Analysts Journal*.
- Gorton, G. & Rouwenhorst, K. G. (2006). Facts and fantasies about commodity futures. *Financial Analysts Journal*.
- Gorton, G., Hayashi, F. & Rouwenhorst, K. G. (2013). The fundamentals of commodity futures returns. *Review of Finance*.
- Koijen, R., Moskowitz, T., Pedersen, L. & Vrugt, E. (2018). Carry. *Journal of Financial Economics*.
