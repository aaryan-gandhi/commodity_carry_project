# Plain-English Explainer
The whole project in five minutes, with no jargon. Use it to explain the project to anyone, or as the basis for a LinkedIn post.
## The idea
**Futures are pre-orders.** An airline agrees today to buy oil in March at a fixed price. Every commodity has a price list of these pre-orders, one per delivery month. That list is the "futures curve".
**Sometimes later is cheaper, sometimes dearer.** If oil is scarce right now, people pay extra to get it now, so later deliveries are cheaper (backwardation). If storage tanks are full, later deliveries cost more (contango).
**The escalator.** You never actually take delivery. You hold a contract for a bit later, and as time passes it becomes the "now" contract. If later is cheaper, your contract drifts *up* as it ages, even if the oil price doesn't move. That is an up escalator. In contango it is a down escalator.
**Why would anyone let you ride the up escalator?** Insurance. A farmer's whole year depends on the harvest price, so they lock in a price by selling futures, and they accept a slightly cheaper price for that certainty. Whoever buys from them is the insurer and earns that discount. The discount should be biggest when supplies are tight, which is exactly when the curve slopes most steeply.
**The strategy.** Every month, line up 12 commodities (oil, gas, gold, copper, wheat, coffee and so on). Buy the 3 with the steepest up escalators, short the 3 with the steepest down escalators, and size them so no single one dominates. Because we buy and short at the same time, we are not betting on commodities going up, only that the "insured" ones beat the "uninsured" ones.
## What we found
- **It worked for a decade.** From 2005 to 2013 it made about 10% a year with small losses.
- **Then it stopped.** From 2014 to 2026 it lost about 4% a year.
- **The escalator never stopped running.** It paid about 12% a year the whole time. But prices increasingly moved in exactly the direction the curve predicted, cancelling the gains. The curve turned out to be mostly a good forecast, with only a small insurance premium on top.
- **Insurers lose in disasters.** The worst month was March 2020 (−20%), when COVID crushed oil demand while we were long oil.
- **It earned most when danger was obvious,** and lost when markets were calm and a shock came out of nowhere, just like real insurance.
- **Data is treacherous.** Bloomberg's continuous price series made natural gas look flat over 20 years. Someone actually holding it lost about a third of their money every year to the down escalator.
## LinkedIn draft
> Commodity futures are pre-orders at a locked price, and every commodity has a price list by delivery month. When supply is tight, later months trade cheaper than now, so a contract you hold drifts up as time passes, like standing on an up escalator. The theory: producers pay a discount to lock in prices, and whoever takes the other side gets paid to be the insurer.
> For our FINMA Markets Capstone, Serena, Cathy and I tested this across 12 commodities from 2005 to 2026. Each month we bought the 3 steepest "up escalators" and shorted the 3 steepest "down escalators", with every rule fixed before we saw a single result.
> The answer: yes, then no. It earned a Sharpe ratio of 1.0 until 2013, then stopped working. The escalator kept paying about 12% a year the whole time, but prices started moving exactly as the curves predicted, cancelling it out.
> Biggest lessons: write your hypothesis before you look at the data, report the variants that make you look worse, and never trust a continuous price series without checking how it rolls. Thanks to Richard Howes for pushing us on the "why" behind every number.
