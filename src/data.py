"""
data.py - load the cleaned panels and turn Bloomberg "generic" prices into
things we can actually trade on (Steps 12-15, 17, 26-27).

The key idea: a generic series like CL2 is NOT one contract. It is "whatever the
2nd contract happens to be today". On the day the front contract expires, CL2
silently switches from (say) the June contract to the July contract. If you just
compute CL2's daily % change across that day, you book the price GAP between June
and July as if it were profit or loss. It isn't - nobody holding a contract earns
that gap. So we rebuild the return an investor actually earns by rolling.
"""
import calendar

import numpy as np
import pandas as pd

from config import DATA_PROCESSED, EXPIRY_RULES, TICKERS


# ---------------------------------------------------------------------------
# Loading (Steps 12-13 were done by clean_panels.py; we read its output)
# ---------------------------------------------------------------------------
def load_panels():
    """Return dict {1: df, 2: df, 3: df}, each indexed by Date, columns = roots."""
    panels = {}
    for depth in (1, 2, 3):
        df = pd.read_csv(DATA_PROCESSED / f"contract_panel_{depth}_clean.csv", parse_dates=["Date"])
        df = df.sort_values("Date").set_index("Date")
        df.columns = [c[: -len(str(depth))] for c in df.columns]  # "CL2" -> "CL"
        panels[depth] = df[TICKERS]
    return panels


# ---------------------------------------------------------------------------
# Expiry calendar (Step 15, version 2)
# ---------------------------------------------------------------------------
def contract_expiries(ticker, start_year=2003, end_year=2029):
    """List of (approx last-trade date, delivery month) for every listed contract."""
    months, months_before, day = EXPIRY_RULES[ticker]
    out = []
    for year in range(start_year, end_year + 1):
        for m in months:
            y, mm = year, m - months_before
            while mm < 1:
                mm += 12
                y -= 1
            d = min(day, calendar.monthrange(y, mm)[1])
            out.append((pd.Timestamp(y, mm, d), pd.Timestamp(year, m, 1)))
    return sorted(out)


def generic_expiries(index, ticker):
    """
    For each trading date, the expiry dates of the contracts sitting in the
    gen1, gen2 and gen3 slots. gen1 = the first contract that has not yet expired.
    Returns a DataFrame with columns exp1, exp2, exp3 and delivery1.
    """
    exps = contract_expiries(ticker)
    exp_dates = pd.DatetimeIndex([e for e, _ in exps])
    deliveries = [d for _, d in exps]
    # first contract whose last-trade date is on/after today
    pos = exp_dates.searchsorted(index, side="left")
    return pd.DataFrame(
        {
            "exp1": exp_dates[pos],
            "exp2": exp_dates[pos + 1],
            "exp3": exp_dates[pos + 2],
            "delivery1": [deliveries[p] for p in pos],
        },
        index=index,
    )


def days_between(index):
    """Calendar days between gen1/gen2 and gen2/gen3 expiries, per date and commodity."""
    d12, d23 = {}, {}
    for t in TICKERS:
        g = generic_expiries(index, t)
        d12[t] = (g["exp2"] - g["exp1"]).dt.days
        d23[t] = (g["exp3"] - g["exp2"]).dt.days
    return pd.DataFrame(d12), pd.DataFrame(d23)


def _roll_evidence(panels, t):
    """
    How strongly each day looks like a roll day, from prices alone.
    On a roll day gen1 today = yesterday's gen2 and gen2 today = yesterday's gen3,
    so matching "across" slots fits better than matching "within" slots.
    Positive = looks like a roll.
    """
    g1, g2, g3 = panels[1][t], panels[2][t], panels[3][t]
    with np.errstate(all="ignore"):
        within = (np.log(g1 / g1.shift())).abs() + (np.log(g2 / g2.shift())).abs()
        across = (np.log(g1 / g2.shift())).abs() + (np.log(g2 / g3.shift())).abs()
    return (within - across).fillna(-np.inf)


def roll_days(index, panels=None, window=3):
    """
    Boolean frame: True on the first trading day the generics show the NEXT contract.

    Start from the exchange calendar (first trading day after expiry), then - if
    prices are supplied - move each roll to whichever day within +/- `window`
    trading days the prices most clearly show the switch. Real last-trade dates
    shift with holidays and business-day rules; the prices tell us exactly when
    Bloomberg's generic actually rolled.
    """
    out = {}
    for t in TICKERS:
        g = generic_expiries(index, t)
        rule = (g["exp1"].ne(g["exp1"].shift()) & g.index.to_series().ne(index[0])).values
        if panels is None:
            out[t] = rule
            continue
        ev = _roll_evidence(panels, t).values
        flags = np.zeros(len(index), dtype=bool)
        for p in np.flatnonzero(rule):
            lo, hi = max(1, p - window), min(len(index), p + window + 1)
            best = lo + int(np.argmax(ev[lo:hi]))
            flags[best if ev[best] > 0 else p] = True
        out[t] = flags
    return pd.DataFrame(out, index=index)


def validate_calendar(panels):
    """
    Evidence that the calendar matches how Bloomberg's generics actually roll.

    On a true roll day, gen1 today is the SAME contract that was gen2 yesterday,
    so |ln(gen1_t / gen2_{t-1})| should be small compared with |ln(gen1_t / gen1_{t-1})|,
    which now spans two different contracts. We report, per commodity, the share of
    calendar roll days where that holds. Commodities with very flat curves (gold,
    silver) give weak evidence either way: the two contracts are priced almost the
    same, which also means a mis-dated roll barely changes their returns.
    """
    # Judge the exchange calendar ON ITS OWN first, then after price refinement.
    rule = roll_days(panels[1].index)
    refined = roll_days(panels[1].index, panels)
    rows = []
    with np.errstate(all="ignore"):
        for t in TICKERS:
            g1, g2 = panels[1][t], panels[2][t]
            same = (np.log(g1 / g2.shift())).abs()
            diff = (np.log(g1 / g1.shift())).abs()
            ok = same < diff
            moved = (rule[t].cumsum() != refined[t].cumsum()).groupby(rule[t].cumsum()).any()
            rows.append(
                {
                    "commodity": t,
                    "roll_events": int(rule[t].sum()),
                    "calendar_exact_day_confirmed": float(ok[rule[t]].mean()),
                    "refined_day_confirmed": float(ok[refined[t]].mean()),
                    "share_of_rolls_moved_by_refinement": float(moved.mean()),
                    "median_price_gap_on_roll_day_pct": float(diff[refined[t]].median() * 100),
                }
            )
    return pd.DataFrame(rows).set_index("commodity")


def check_snapshot():
    """Compare the calendar with the LAST_TRADEABLE_DT snapshot from Step 7."""
    snap = pd.read_csv(DATA_PROCESSED.parent / "raw" / "commoditiycarriesfuturedata.csv", encoding="utf-8-sig")
    snap["LAST_TRADEABLE_DT"] = pd.to_datetime(snap["LAST_TRADEABLE_DT"], dayfirst=True)
    # The snapshot was taken on the last date in the price data.
    asof = pd.DatetimeIndex([pd.Timestamp("2026-09-09")])
    rows = []
    for t in TICKERS:
        g = generic_expiries(asof, t).iloc[0]
        for k in (1, 2, 3):
            actual = snap.loc[(snap["Commodity"] == t) & (snap["Contract"] == k), "LAST_TRADEABLE_DT"].iloc[0]
            rows.append({"commodity": t, "generic": k, "bloomberg": actual.date(), "calendar": g[f"exp{k}"].date(),
                         "days_off": (g[f"exp{k}"] - actual).days})
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# Returns an investor actually earns (Steps 26-27)
# ---------------------------------------------------------------------------
def held_returns(panels, held="gen2"):
    """
    Daily simple returns from holding the chosen generic and rolling it.

    Normal day:   r = gen_k(t) / gen_k(t-1) - 1           (same contract both days)
    Roll day:     r = gen_{k-1}(t) / gen_k(t-1) - 1        (yesterday's gen_k is today's gen_{k-1})
    then switch into the new gen_k at today's close.

    For gen1 on a roll day the contract held yesterday has expired, so the
    investor rolled into yesterday's gen2 at yesterday's close: same formula with k-1 = 1.
    """
    k = 2 if held == "gen2" else 1
    rolls = roll_days(panels[1].index, panels)
    px = panels[k]
    normal = px / px.shift() - 1
    roll = panels[1] / panels[2].shift() - 1
    ret = normal.where(~rolls, roll)
    # A % return from a NEGATIVE starting price is meaningless. This only ever
    # happens to WTI gen1 on 21 Apr 2020 (prior close -$37.63). The day before,
    # 20 Apr, is kept: a gen1 holder really did lose ~306% of notional that day.
    prev = px.shift().where(~rolls, panels[2].shift())
    return ret.mask(prev <= 0)


def raw_generic_returns(panels, held="gen2"):
    """Daily % change of the generic series WITHOUT the roll correction (for comparison only)."""
    k = 2 if held == "gen2" else 1
    return panels[k] / panels[k].shift() - 1


def realised_vol(daily_returns, lookback):
    """Annualised rolling volatility (Step 17)."""
    return daily_returns.rolling(lookback, min_periods=int(lookback * 0.8)).std() * np.sqrt(252)
