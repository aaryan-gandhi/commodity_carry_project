"""
portfolio.py - turn +1 / 0 / -1 signals into position sizes (Steps 21-24).

Order of operations, and why:
  21. Inverse-volatility weights WITHIN each leg  -> each name carries similar risk
  22. Long leg and short leg each sum to 50%      -> book is dollar-neutral, so a
      general rise or fall in commodities mostly cancels out
  23. Scale the whole book to a 10% volatility target, using the trailing
      covariance of the positions just chosen     -> constant risk through time
  24. Cap gross exposure at 2x                    -> never lever up hard in calm markets
"""
import numpy as np
import pandas as pd


def leg_weights(signal_row, vols, weighting="inverse_vol"):
    """Steps 21-22 for one date. Returns weights with long leg = +0.5, short leg = -0.5."""
    w = pd.Series(0.0, index=signal_row.index)
    for side in (1.0, -1.0):
        names = signal_row.index[signal_row == side]
        if len(names) == 0:
            continue
        if weighting == "inverse_vol":
            v = vols.reindex(names)
            raw = 1.0 / v.where(v > 0)
            if raw.isna().any():          # not enough history yet -> fall back to equal
                raw = pd.Series(1.0, index=names)
        else:
            raw = pd.Series(1.0, index=names)
        w[names] = side * 0.5 * raw / raw.sum()
    return w


def vol_scale(weights, trailing_returns, target, max_gross):
    """
    Step 23-24. Scalar that sets the book's ex-ante volatility to `target`.

    Ex-ante = the volatility these exact weights WOULD have had over the trailing
    window. Using the chosen positions (rather than last month's realised P&L)
    matters because the names change every month.
    """
    if target is None:
        return 1.0
    names = weights.index[weights != 0]
    r = trailing_returns[names].dropna(how="all").fillna(0.0)
    if len(r) < 20:
        return 1.0
    port_vol = float(np.sqrt(weights[names].values @ r.cov().values @ weights[names].values * 252))
    if port_vol <= 0:
        return 1.0
    gross = weights.abs().sum()
    return min(target / port_vol, max_gross / gross)


def build_weights(signals, daily_returns, vols, weighting, vol_target, max_gross, lookback):
    """Weights at every rebalance date (decided on that day's close)."""
    out, scalars = {}, {}
    for dt, row in signals.iterrows():
        if row.isna().all():
            continue
        w = leg_weights(row, vols.loc[dt], weighting)
        hist = daily_returns.loc[:dt].tail(lookback)
        s = vol_scale(w, hist, vol_target, max_gross)
        out[dt] = w * s
        scalars[dt] = s
    return pd.DataFrame(out).T, pd.Series(scalars)
