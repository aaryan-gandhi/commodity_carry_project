"""
signal.py - turn futures curves into a ranking (Steps 14, 14b, 16, 18-20).

CARRY (roll yield), annualised:

    carry = (F_near / F_far - 1) * 365 / days_between_expiries

Positive  -> near contract dearer than far -> BACKWARDATION -> holding the far
             contract drifts UP as it ages ("up escalator").
Negative  -> CONTANGO -> holding it drifts DOWN ("down escalator").

WHY ANNUALISE: a 2% gap between contracts one month apart (crude) is a much
steeper curve than a 2% gap between contracts three months apart (corn).
Dividing by the real time between them puts every commodity on the same scale.

WHY RANK INSTEAD OF USING THE NUMBER DIRECTLY: carry has huge outliers near
expiry (WTI hit about -3,500% annualised on 20 Apr 2020). Ranking only asks
"which commodities are most backwardated relative to the others right now", so
one crazy number cannot blow up the portfolio.
"""
import numpy as np
import pandas as pd

from config import SEASONAL_MIN_YEARS, TICKERS
from data import days_between


def carry(panels):
    """Daily annualised carry: carry_12 (gen1 vs gen2) and carry_23 (gen2 vs gen3)."""
    d12, d23 = days_between(panels[1].index)
    c12 = (panels[1] / panels[2] - 1) * 365 / d12
    c23 = (panels[2] / panels[3] - 1) * 365 / d23
    return c12, c23, d12, d23


def rebalance_dates(index, freq="M"):
    """Last trading day of each month (or week)."""
    s = index.to_series()
    period = "M" if freq == "M" else "W-FRI"
    return pd.DatetimeIndex(s.groupby(s.dt.to_period(period)).max().values)


def seasonally_adjust(monthly_carry, min_years=SEASONAL_MIN_YEARS):
    """
    Step 14b. Carry minus its own historical average for the same calendar month.

    WHY: natural gas, heating oil and grains have curves shaped by the CALENDAR,
    not just by scarcity. Gas for January delivery is always dearer than gas for
    April (winter heating), so in autumn the gas curve looks "backwardated" every
    single year. That is predictable seasonality, not a risk premium, and the raw
    signal would mistake it for carry. Subtracting "what this commodity's curve
    normally looks like in this month" leaves only the unusual part - the part
    the theory of storage says reflects scarcity.

    NO LOOK-AHEAD: the average for e.g. October 2015 uses only Octobers 2005-2014.
    """
    out = monthly_carry.copy() * np.nan
    month = monthly_carry.index.month
    for m in range(1, 13):
        rows = month == m
        hist = monthly_carry[rows]
        past_mean = hist.expanding(min_periods=min_years).mean().shift(1)
        out[rows] = hist - past_mean
    return out


def relative_to_own_history(monthly_carry, window=60, min_months=36):
    """
    Carry minus the commodity's own trailing 5-year average carry.

    WHY (Richard's "the equation is a bit simplistic" / the v2 draft's residual
    signal): the cost-of-carry model says a curve "should" sit at -(r + u),
    interest plus storage. Two things follow:
      * r is the same USD rate for every commodity on a given day, so adding it
        does not change the cross-sectional RANKING at all;
      * u (storage + insurance) differs by commodity but has no market series,
        so any number we typed in would be a guess.
    A commodity's own long-run average carry is a data-driven estimate of its
    normal "-(r + u)". Subtracting it ranks commodities on how unusual their
    curve is today, i.e. implied convenience yield / scarcity, not on how
    expensive they always are to store. No look-ahead: past months only.
    """
    past = monthly_carry.rolling(window, min_periods=min_months).mean().shift(1)
    return monthly_carry - past


def monthly_snapshot(daily_signal, dates):
    """Step 16: sample the daily signal on rebalance dates (what the ranking actually sees)."""
    return daily_signal.reindex(dates)


def rank_signals(snapshot, n_long=3, n_short=3):
    """
    Steps 18-20. At each date: +1 for the n_long highest-carry commodities,
    -1 for the n_short lowest, 0 otherwise. Commodities with no data that day are
    skipped (e.g. Brent on 3 Jan 2005).
    """
    sig = pd.DataFrame(0.0, index=snapshot.index, columns=snapshot.columns)
    for dt, row in snapshot.iterrows():
        row = row.dropna()
        if len(row) < n_long + n_short:
            sig.loc[dt] = np.nan
            continue
        ordered = row.sort_values()
        sig.loc[dt, ordered.index[-n_long:]] = 1.0
        sig.loc[dt, ordered.index[:n_short]] = -1.0
    return sig
