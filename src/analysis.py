"""
analysis.py - performance, hypothesis tests and validation (Steps 31-37, H1-H4).

Each function answers one question from the README. The docstring says which
question and why that test answers it.
"""
import numpy as np
import pandas as pd
import statsmodels.api as sm

import backtest as bt
from config import (BASE, NAMES, REGIME_VOL_LOOKBACK, SECTORS, SPLIT_DATE, STRESS_WINDOWS,
                    SUB_PERIODS, TICKERS)
from data import realised_vol, raw_generic_returns


# ---------------------------------------------------------------------------
# Step 31: the stat block
# ---------------------------------------------------------------------------
def nw_tstat(x, lags=3):
    """t-stat of the mean with Newey-West errors (monthly returns are slightly autocorrelated)."""
    x = pd.Series(x).dropna()
    if len(x) < 12:
        return np.nan
    fit = sm.OLS(x.values, np.ones(len(x))).fit(cov_type="HAC", cov_kwds={"maxlags": lags})
    return float(fit.tvalues[0])


def stats(monthly):
    """
    Futures returns are already EXCESS returns (a futures position needs only
    margin, which earns cash interest separately), so Sharpe = mean / vol with no
    risk-free rate subtracted.
    """
    m = pd.Series(monthly).dropna()
    if len(m) < 2:
        return {}
    wealth = (1 + m).cumprod()
    dd = wealth / wealth.cummax() - 1
    years = len(m) / 12
    cagr = wealth.iloc[-1] ** (1 / years) - 1
    downside = np.sqrt((m.clip(upper=0) ** 2).mean()) * np.sqrt(12)
    mdd = dd.min()
    return {
        "months": len(m),
        "ann_return": m.mean() * 12,
        "cagr": cagr,
        "ann_vol": m.std() * np.sqrt(12),
        "sharpe": m.mean() / m.std() * np.sqrt(12),
        "sortino": m.mean() * 12 / downside if downside > 0 else np.nan,
        "max_drawdown": mdd,
        "calmar": cagr / abs(mdd) if mdd < 0 else np.nan,
        "hit_rate": (m > 0).mean(),
        "skew": m.skew(),
        "excess_kurtosis": m.kurt(),
        "worst_month": m.min(),
        "best_month": m.max(),
        "t_stat_mean": nw_tstat(m),
    }


def stat_table(series_dict):
    return pd.DataFrame({k: stats(v) for k, v in series_dict.items()}).T


def to_ts(monthly):
    s = monthly.copy()
    s.index = s.index.to_timestamp("M")
    return s


def period_slice(monthly, start, end):
    s = to_ts(monthly)
    return s.loc[start:end]


# ---------------------------------------------------------------------------
# H2: is the return the escalator (carry) or price luck?
# ---------------------------------------------------------------------------
def monthly_components(ctx):
    """
    For every commodity and holding month, split the log return of holding gen2 into:
      carry part = the curve slope at the START of the month (gen2 vs gen3,
                   because gen2 is what we hold) x the fraction of the gap that
                   passes during the month. This is what you would earn if the
                   curve shape stayed exactly the same - pure escalator.
      price part = everything else (the whole curve moving up or down).
    WHY this split: if futures prices were perfect forecasts, the price part
    would on average cancel the carry part. If carry survives, it is a premium.
    """
    dates = ctx.month_ends
    r = np.log1p(ctx.returns["gen2"].fillna(0.0))
    period = pd.Series(np.searchsorted(dates, r.index, side="left"), index=r.index)
    # day t belongs to the holding period that started at the previous month-end
    total = r.groupby(period.values).sum()
    total.index = dates[total.index]
    start = dates[:-1]
    total = total.reindex(dates[1:])
    total.index = start                                   # index = start of holding month
    days = pd.Series((dates[1:] - dates[:-1]).days, index=start)
    slope = np.log(ctx.panels[2] / ctx.panels[3]).reindex(start)
    carry_part = slope.mul(days, axis=0) / ctx.d23.reindex(start)
    price_part = total - carry_part
    return total, carry_part, price_part


def decomposition(ctx, res):
    """Portfolio-level carry vs price contribution (annualised, before costs)."""
    total, carry_part, price_part = monthly_components(ctx)
    w = res["weights"].reindex(total.index).dropna(how="all")
    out = {}
    for name, comp in [("total", total), ("carry_part", carry_part), ("price_part", price_part)]:
        out[name] = (w * comp.reindex(w.index)).sum(axis=1)
    df = pd.DataFrame(out)
    return df


def commodity_carry_vs_return(ctx):
    """
    Long-only, one commodity at a time: average carry part vs average total return.
    The classic picture (Erb & Harvey 2006): commodities whose curves were usually
    backwardated earned more; those usually in contango (natural gas) lost money
    even when prices rose.
    """
    total, carry_part, price_part = monthly_components(ctx)
    raw = raw_generic_returns(ctx.panels, "gen2")
    out = pd.DataFrame({
        "name": pd.Series(NAMES),
        "sector": pd.Series(SECTORS),
        "avg_carry_part_ann": carry_part.mean() * 12,
        "avg_price_part_ann": price_part.mean() * 12,
        "avg_total_return_ann": total.mean() * 12,
        "raw_generic_return_ann": np.log1p(raw.fillna(0)).mean() * 252,
        "share_of_months_backwardated": (ctx.c12.reindex(ctx.month_ends) > 0).mean(),
        "median_carry_12": ctx.c12.reindex(ctx.month_ends).median(),
    }).reindex(TICKERS)
    return out


def carry_regression(ctx):
    """
    Pooled regression across commodities and months:
        next-month return (demeaned across commodities) = a + b x carry (demeaned) + e
    Reading b:  b = 0 -> the curve slope is a pure forecast, carry earns nothing.
                b = 1 -> the curve is a pure premium, carry is earned in full.
                0 < b -> part forecast, part premium (what the theory predicts).
    Demeaning each month removes "all commodities went up" - the same thing the
    long-short portfolio does. Errors are clustered by month.
    """
    total, carry_part, _ = monthly_components(ctx)
    rows = []
    for label, x in [("held-contract carry (gen2 vs gen3)", carry_part),
                     ("signal carry (gen1 vs gen2)", (ctx.c12.reindex(total.index) / 12))]:
        y_d = total.sub(total.mean(axis=1), axis=0)
        x_d = x.sub(x.mean(axis=1), axis=0)
        df = pd.DataFrame({"y": y_d.stack(), "x": x_d.stack()}).dropna()
        # winsorise carry at 1%/99% so a handful of expiry-day extremes (Apr 2020) don't drive b
        lo, hi = df["x"].quantile([0.01, 0.99])
        df["x"] = df["x"].clip(lo, hi)
        groups = df.index.get_level_values(0).astype("int64")
        fit = sm.OLS(df["y"], sm.add_constant(df["x"])).fit(cov_type="cluster", cov_kwds={"groups": groups})
        rows.append({"carry_measure": label, "beta": fit.params["x"], "t_stat": fit.tvalues["x"],
                     "ci_low": fit.conf_int().loc["x", 0], "ci_high": fit.conf_int().loc["x", 1],
                     "r_squared": fit.rsquared, "observations": int(fit.nobs)})
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# H3: does a steeper carry gap predict higher returns?
# ---------------------------------------------------------------------------
def spread_test(res):
    """
    Each month: carry spread = average carry of the 3 longs minus the 3 shorts.
    Split months into thirds by that spread and compare the NEXT month's return.
    WHY: if carry is a premium for scarcity, months with a bigger scarcity gap
    between our longs and shorts should pay more.
    """
    snap, sig = res["snapshot"], res["signals"]
    spread = (snap.where(sig == 1).mean(axis=1) - snap.where(sig == -1).mean(axis=1)).dropna()
    nxt = to_ts(res["monthly"])
    spread.index = spread.index.to_period("M").to_timestamp("M")
    nxt.index = (nxt.index.to_period("M") - 1).to_timestamp("M")   # return earned in the month AFTER the signal
    df = pd.DataFrame({"spread": spread, "next_return": nxt}).dropna()
    df["tercile"] = pd.qcut(df["spread"], 3, labels=["narrow", "middle", "wide"])
    g = df.groupby("tercile", observed=True)["next_return"]
    table = pd.DataFrame({
        "months": g.size(),
        "avg_spread_ann": df.groupby("tercile", observed=True)["spread"].mean(),
        "avg_next_month_return_ann": g.mean() * 12,
        "sharpe": g.mean() / g.std() * np.sqrt(12),
        "hit_rate": g.apply(lambda x: (x > 0).mean()),
    })
    x = df["spread"].clip(*df["spread"].quantile([0.01, 0.99]))
    fit = sm.OLS(df["next_return"], sm.add_constant(x)).fit(cov_type="HAC", cov_kwds={"maxlags": 3})
    return table, {"slope": float(fit.params.iloc[1]), "t_stat": float(fit.tvalues.iloc[1]), "months": int(fit.nobs)}, df


# ---------------------------------------------------------------------------
# H4: do losses cluster in high-volatility regimes?
# ---------------------------------------------------------------------------
def regime_test(ctx, res, ew_monthly):
    """
    Regime known at the START of each month: average 60-day vol of the 12
    commodities above its full-sample median = "high vol". One rule, fixed in advance.
    """
    vols = realised_vol(ctx.returns["gen2"], REGIME_VOL_LOOKBACK).mean(axis=1)
    level = vols.reindex(ctx.month_ends)
    regime = (level > level.median()).map({True: "high vol", False: "low vol"})
    regime.index = (regime.index.to_period("M") + 1)        # applies to the following month
    rows, labelled = {}, {}
    for name, m in [("carry strategy", res["monthly"]), ("equal-weight long-only", ew_monthly)]:
        df = pd.DataFrame({"r": m, "regime": regime.reindex(m.index)}).dropna()
        labelled[name] = df
        for reg, grp in df.groupby("regime"):
            s = stats(grp["r"])
            rows[(name, reg)] = {k: s[k] for k in ["months", "ann_return", "ann_vol", "sharpe", "hit_rate", "worst_month", "skew"]}
    return pd.DataFrame(rows).T, labelled


# ---------------------------------------------------------------------------
# Steps 32-36: attribution, splits, sensitivity, stress
# ---------------------------------------------------------------------------
def commodity_contribution(ctx, res):
    """Average annual P&L by commodity, split into time spent long and short (gross of costs)."""
    w = res["daily_weights"]
    r = ctx.returns[res["params"]["held"]].reindex(w.index).fillna(0.0)
    pnl = w * r
    yrs = len(w) / 252
    return pd.DataFrame({
        "name": pd.Series(NAMES),
        "from_long_positions_ann": pnl.where(w > 0, 0).sum() / yrs,
        "from_short_positions_ann": pnl.where(w < 0, 0).sum() / yrs,
        "total_ann": pnl.sum() / yrs,
        "share_of_time_long": (w > 0).mean(),
        "share_of_time_short": (w < 0).mean(),
    }).reindex(TICKERS).sort_values("total_ann", ascending=False)


def subperiods(monthly_dict):
    rows = {}
    periods = [("pre-2014", "2005-01-01", "2013-12-31"), ("post-2014", SPLIT_DATE, "2026-12-31")] + SUB_PERIODS
    for label, a, b in periods:
        for name, m in monthly_dict.items():
            s = stats(period_slice(m, a, b))
            rows[(label, name)] = {k: s.get(k) for k in ["months", "ann_return", "ann_vol", "sharpe", "max_drawdown", "hit_rate"]}
    return pd.DataFrame(rows).T


VARIANTS = {
    "Base case (as specified)": {},
    "Top 2 / bottom 2": {"n_long": 2, "n_short": 2},
    "Top 4 / bottom 4": {"n_long": 4, "n_short": 4},
    "20-day vol lookback": {"vol_lookback": 20},
    "90-day vol lookback": {"vol_lookback": 90},
    "Weekly rebalance": {"rebalance": "W"},
    "Equal weights (no inverse-vol)": {"weighting": "equal"},
    "Exclude energy": {"exclude": ["CL", "CO", "NG", "HO"]},
    "Exclude agriculture": {"exclude": ["C", "W", "S", "SB", "KC"]},
    "No volatility target": {"vol_target": None},
    "Signal from 2nd vs 3rd contract": {"signal": "carry_23"},
    "Seasonally adjusted signal": {"signal": "carry_12_sa"},
    "Carry vs own 5-yr average (residual)": {"signal": "carry_12_rel"},
    "No trading costs": {"cost_multiplier": 0.0},
    "Double trading costs": {"cost_multiplier": 2.0},
    "Hold front contract (gen1)": {"held": "gen1"},
}


def sensitivity(ctx, common_start="2008-06"):
    """
    Step 35. Every variant, reported - not just the best one.
    Also shown over a common period from mid-2008, because the seasonal
    adjustment needs 3 years of history before it can start.
    """
    rows, runs = {}, {}
    for label, ov in VARIANTS.items():
        res = bt.run_carry(ctx, **ov)
        runs[label] = res
        m = res["monthly"]
        s = stats(m)
        sc = stats(m.loc[common_start:])
        rows[label] = {
            "start": str(m.index[0]),
            "ann_return": s["ann_return"], "ann_vol": s["ann_vol"], "sharpe": s["sharpe"],
            "max_drawdown": s["max_drawdown"], "t_stat_mean": s["t_stat_mean"],
            "sharpe_common_period_2008_06_on": sc["sharpe"],
            "avg_annual_turnover": res["turnover"].sum() / (len(m) / 12),
        }
    return pd.DataFrame(rows).T, runs


def stress(ctx, res, ew):
    """Step 36. Named episodes, with the positions held going in."""
    rows = []
    for label, a, b in STRESS_WINDOWS:
        d = res["daily"].loc[a:b]
        e = ew["daily"].loc[a:b]
        wealth = (1 + d).cumprod()
        w0 = res["weights"].loc[:pd.Timestamp(a) - pd.Timedelta(days=1)].iloc[-1]
        rows.append({
            "episode": label,
            "carry_strategy_return": wealth.iloc[-1] - 1,
            "carry_max_drawdown_in_window": (wealth / wealth.cummax() - 1).min(),
            "equal_weight_long_return": (1 + e).prod() - 1,
            "long_going_in": ", ".join(NAMES[t] for t in w0.index[w0 > 0]),
            "short_going_in": ", ".join(NAMES[t] for t in w0.index[w0 < 0]),
        })
    return pd.DataFrame(rows)


def april_2020(ctx, res):
    """What happened to the contract we held vs the front contract during negative WTI."""
    p1, p2 = ctx.panels[1]["CL"].loc["2020-04-14":"2020-04-24"], ctx.panels[2]["CL"].loc["2020-04-14":"2020-04-24"]
    w = res["daily_weights"]["CL"].loc["2020-04-14":"2020-04-24"]
    return pd.DataFrame({"WTI gen1 (front)": p1, "WTI gen2 (held)": p2, "strategy weight in WTI": w})


def correlations(monthly_dict):
    return pd.DataFrame({k: to_ts(v) for k, v in monthly_dict.items()}).dropna().corr()
