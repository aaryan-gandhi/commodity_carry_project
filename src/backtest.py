"""
backtest.py - simulate the strategy day by day (Steps 25-30).

LOOK-AHEAD GUARD (Step 25), enforced in `simulate`:
    weights decided with data up to the close of day t are only applied to
    returns from day t+1 onwards.  -> `daily_w = ... .ffill().shift(1)`

Everything the signal uses at date t (prices, carry, volatility, the seasonal
average) is computed from data on or before t. The only thing that uses the
whole sample is the H4 regime split in analysis.py, which is a description of
results, not an input to trading.
"""
import numpy as np
import pandas as pd

import carry_signal as cs
from config import BASE, COST_BPS, TICKERS, TREND_LOOKBACK
from data import held_returns, load_panels, realised_vol, roll_days
from portfolio import build_weights, vol_scale


class Context:
    """Everything that doesn't depend on strategy parameters, computed once."""

    def __init__(self):
        self.panels = load_panels()
        self.index = self.panels[1].index
        self.rolls = roll_days(self.index, self.panels)
        self.returns = {h: held_returns(self.panels, h) for h in ("gen1", "gen2")}
        self.c12, self.c23, self.d12, self.d23 = cs.carry(self.panels)
        self.month_ends = cs.rebalance_dates(self.index, "M")
        self.c12_sa_monthly = cs.seasonally_adjust(self.c12.reindex(self.month_ends))
        self.c12_rel_monthly = cs.relative_to_own_history(self.c12.reindex(self.month_ends))


def simulate(weights, daily_returns, rolls, cost_multiplier=1.0):
    """
    Run a set of rebalance-date weights through daily returns.

    Costs (in bps of notional, per commodity, from universe.csv):
      * rebalance: sum |new weight - old weight| x cost, on the first day of the new weights
      * roll:      2 x |weight| x cost on each roll day of a held contract (sell old, buy new)
    """
    idx = daily_returns.index
    weights = weights.reindex(columns=TICKERS).fillna(0.0)
    # ---- Step 25: decide on t's close, earn from t+1 ----
    daily_w = weights.reindex(idx).ffill().shift(1).fillna(0.0)
    r = daily_returns.fillna(0.0)
    gross = (daily_w * r).sum(axis=1)

    bps = pd.Series(COST_BPS).reindex(TICKERS) / 1e4 * cost_multiplier
    turnover = weights.diff().abs()
    turnover.iloc[0] = weights.iloc[0].abs()
    rebal_cost = (turnover * bps).sum(axis=1).reindex(idx).shift(1).fillna(0.0)
    roll_cost = (daily_w.abs() * rolls.astype(float) * 2 * bps).sum(axis=1)
    costs = rebal_cost + roll_cost
    net = gross - costs

    first = daily_w.abs().sum(axis=1).gt(0).idxmax()
    net, gross, costs = net.loc[first:], gross.loc[first:], costs.loc[first:]
    return {
        "daily": net,
        "daily_gross": gross,
        "daily_costs": costs,
        "monthly": (1 + net).groupby(net.index.to_period("M")).prod() - 1,
        "monthly_gross": (1 + gross).groupby(gross.index.to_period("M")).prod() - 1,
        "weights": weights,
        "daily_weights": daily_w.loc[first:],
        "turnover": turnover.sum(axis=1),
    }


def run_carry(ctx, **overrides):
    """The carry strategy. Any BASE parameter can be overridden for robustness tests."""
    p = {**BASE, **overrides}
    r = ctx.returns[p["held"]]
    vols = realised_vol(r, p["vol_lookback"])

    if p["signal"] in ("carry_12_sa", "carry_12_rel"):
        if p["rebalance"] != "M":
            raise ValueError("history-adjusted signals are defined on month-ends")
        dates = ctx.month_ends
        snap = ctx.c12_sa_monthly if p["signal"] == "carry_12_sa" else ctx.c12_rel_monthly
    else:
        dates = cs.rebalance_dates(ctx.index, p["rebalance"])
        daily = ctx.c12 if p["signal"] == "carry_12" else ctx.c23
        snap = cs.monthly_snapshot(daily, dates)

    if p["exclude"]:
        snap = snap.drop(columns=list(p["exclude"]))
    # need a full vol history before trading starts
    start = vols.dropna(how="all").index[0]
    snap = snap.loc[start:].dropna(how="all")
    signals = cs.rank_signals(snap, p["n_long"], p["n_short"]).reindex(columns=r.columns, fill_value=0.0)
    weights, scalars = build_weights(signals, r, vols, p["weighting"], p["vol_target"], p["max_gross"], p["vol_lookback"])
    res = simulate(weights, r, ctx.rolls, p["cost_multiplier"])
    res.update(signals=signals, snapshot=snap, scalars=scalars, params=p)
    return res


def run_equal_weight_long(ctx, held="gen2"):
    """
    Benchmark: hold all 12 commodities, equal weight, rebalanced monthly, same costs.
    WHY: answers "did we just earn the commodity market?" Bloomberg's BCOM index
    would be the standard benchmark, but it needs a fresh terminal pull (Step 10);
    an equal-weight basket built from our own data is the transparent substitute.
    """
    r = ctx.returns[held]
    dates = ctx.month_ends
    avail = r.notna().reindex(dates)
    w = avail.astype(float).div(avail.sum(axis=1), axis=0)
    return simulate(w, r, ctx.rolls)


def run_trend(ctx, held="gen2"):
    """
    Step 37 comparison: 12-month time-series momentum on the same 12 commodities.
    Long if the past year's return is positive, short if negative, inverse-vol
    weighted and targeted to the same 10% volatility.
    WHY: carry and trend are the two classic commodity strategies. If they are not
    highly correlated, they diversify each other - a useful portfolio insight.
    """
    r = ctx.returns[held]
    vols = realised_vol(r, BASE["vol_lookback"])
    past = (1 + r.fillna(0)).rolling(TREND_LOOKBACK).apply(np.prod, raw=True) - 1
    out = {}
    for dt in ctx.month_ends:
        if dt not in past.index or past.loc[dt].isna().all() or vols.loc[dt].isna().all():
            continue
        sgn = np.sign(past.loc[dt]).fillna(0)
        inv = (1 / vols.loc[dt]).where(sgn != 0).fillna(0)
        if inv.sum() == 0:
            continue
        w = sgn * inv / inv.sum()
        s = vol_scale(w, r.loc[:dt].tail(BASE["vol_lookback"]), BASE["vol_target"], BASE["max_gross"])
        out[dt] = w * s
    return simulate(pd.DataFrame(out).T, r, ctx.rolls)
