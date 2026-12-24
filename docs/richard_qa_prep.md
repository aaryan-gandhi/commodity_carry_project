# Richard Q&A Prep
Answers to the questions Richard raised on 23 Oct (see Tab 1), plus the questions he is most likely to ask next. Every number is in the Final Strategy Report tab and the GitHub repo.
## His 23 Oct questions
### "Other than producers selling, why would a market be in steep backwardation?"
- **Convenience yield.** When inventories are low, a barrel today is worth more than a barrel next month because it keeps a refinery running or a factory supplied. People pay up for the near contract.
- **Temporary shocks hit the front of the curve hardest.** An outage, an OPEC+ cut, a war or a pipeline failure raises near prices much more than prices a year out, because the market expects the shortage to ease.
- **Backwardation cannot be arbitraged away.** Contango is capped: if far contracts get too dear, traders buy, store and sell forward. Nobody can "short" inventory they do not have, so backwardation has no ceiling.
- **Hedging is asymmetric.** A gold miner with debt *must* lock in prices; a consumer like General Mills wants to hedge but can wait. Net hedging pressure is usually on the selling side, which pushes futures below expected spot.
### "The strategy buys the back of the curve and sells nearer months. Under what conditions?"
We hold the 2nd contract. When a commodity is in backwardation, that contract is cheaper than the front one, and it rolls up towards the front price as it ages. We only take that position when the commodity ranks in the top three for carry across all 12, i.e. when it is *relatively* scarce. The evidence on conditions: it paid well before 2014 (Sharpe 1.0), and it paid when markets were already volatile (Sharpe 0.9). It lost money when markets were calm and a shock arrived unannounced (Sharpe −0.4).
### "For gold, test whether contango is below the interest rate"
Gold's annualised contango tracks US short rates almost exactly: about 0% from 2009 to 2015 and about 5.5% in 2023–24 (report figure 12). Gold was never backwardated at a month-end. Its curve is a financing curve, not a scarcity curve, so gold rarely ranks as high carry. The precise test (contango minus the 3-month T-bill rate = implied lease rate) needs the USGG3M series from Bloomberg, which is build step 9 and the main data gap.
### "The equation is a bit simplistic"
We tested two richer versions:
- **Cost-of-carry residual:** carry relative to its "fair" level of −(interest + storage). The interest rate is identical for every commodity on a given day, so it cannot change a cross-sectional ranking. Storage costs have no market series, so we estimated each commodity's normal level from its own 5-year average carry. Result: Sharpe −0.08, worse than raw carry (0.16). The structural part (gas is always in contango and keeps losing) is real information that the residual throws away.
- **Seasonal adjustment:** carry relative to the same calendar month in past years. Result: Sharpe 0.12. Gas does look "scarce" every autumn, but removing that also removed real information.
Both are reported, not hidden. We kept the pre-committed raw signal as the base case because switching after seeing results is data mining.
### "Look at different geographies"
WTI and Brent are the same commodity in two places. WTI is delivered at Cushing, Oklahoma, so its front contract reflects local storage. Brent reflects the global seaborne market. In our data Brent was backwardated in 54% of month-ends versus 38% for WTI, and Brent's carry was about 5 points a year higher on average. In the strategy Brent was a net winner (+1.1% a year) and WTI a net loser (−1.0%). Location matters: a full Cushing tank can put WTI in contango while the world is short of oil.
## Questions he is likely to ask next
### "Is a t-stat of 0.7 anything?"
No. Over the full sample we cannot reject zero. That is the honest result. Before 2014 the t-stat is above 3; after 2014 the strategy lost money. The finding is that the premium was real and then disappeared, not that carry works.
### "Why did it stop working after 2014?"
The escalator kept paying (+11.8% a year throughout). What changed is that prices started moving as the curves predicted, so the roll gains were cancelled. It was *not* a lack of backwardation: curves were backwardated more often after 2014 (29% of month-ends vs 18%). Candidate explanations are crowding, two oil crashes landing on long-backwardation positions, and more financialised, better-informed curves. We cannot separate them with this data.
### "How do I know you didn't data-mine this?"
Every parameter was written in the README on 19 Oct before any backtest ran. All 16 variants are reported, including the ones that look better (top 4/bottom 4 at 0.38), and we did not switch to them. Every judgment call is in the decisions log with its reason.
### "What's the biggest risk?"
A carry crash: −20% in March 2020, when the book was long Brent, heating oil and sugar as COVID hit demand. Negative skew (−1.1) is the signature of selling insurance.
### "What would you do with more time?"
Add inventory data (EIA Cushing stocks, USDA stocks-to-use) to sharpen the scarcity signal; add sector caps; combine carry with trend (correlation 0.17); pull BCOM and T-bill data to finish the benchmark and the gold test.
### "What did you learn that surprised you?"
- Bloomberg's continuous prices can make natural gas look flat (−3% a year) when a holder lost 34% a year.
- The popular story that shale pushed oil into permanent contango is not what our data shows.
- H4 came out backwards: carry is paid when danger is visible and lost when it isn't.
