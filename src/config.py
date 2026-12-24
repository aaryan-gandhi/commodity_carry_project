"""
config.py - every setting the strategy uses, in one place, with the reason for each.

WHY ONE FILE: the README promises the strategy was specified *before* we looked at
results. Keeping every parameter here (and nowhere else) makes that auditable: the
git history of this file is the record of what was fixed and when. Robustness
variants override these values explicitly in analysis.py; they never edit this file.
"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA_PROCESSED = ROOT / "data" / "processed"
OUTPUT_TABLES = ROOT / "output" / "tables"
OUTPUT_FIGURES = ROOT / "output" / "figures"
UNIVERSE_PATH = ROOT / "config" / "universe.csv"

# ---------------------------------------------------------------------------
# Universe
# ---------------------------------------------------------------------------
# The panel files use Bloomberg roots as column prefixes (CL1, CL2, ...).
UNIVERSE = pd.read_csv(UNIVERSE_PATH).set_index("root")
TICKERS = list(UNIVERSE.index)
NAMES = UNIVERSE["name"].to_dict()
SECTORS = UNIVERSE["sector"].to_dict()
COST_BPS = UNIVERSE["cost_bps"].to_dict()

# ---------------------------------------------------------------------------
# Expiry calendar (Step 15, "Version 2")
# ---------------------------------------------------------------------------
# WHY: roll yield is a price gap divided by the TIME between the two contracts.
# The original Step 15 code assumed 30 days for every energy/metal and 60 for
# every agricultural. That is wrong for gold (contracts ~61 days apart), silver and
# copper (~91 days on Bloomberg's generic cycle), sugar (up to ~150 days) and
# soybeans (~30-60 days). Because the strategy RANKS commodities against each other,
# a wrong denominator moves names in and out of the top/bottom three.
#
# HOW: each exchange publishes a fixed contract-month cycle and a last-trade rule.
# For each commodity we store (listed months, months-before-delivery, approx day).
# The rules were checked two ways (see data.validate_calendar):
#   1. they reproduce the LAST_TRADEABLE_DT snapshot pulled from Bloomberg (Step 7);
#   2. the dates line up with the days the generic series actually roll, which we
#      can see in the prices (gen1 on roll day ~ gen2 the day before).
# An approximate day (e.g. "21st" when the true rule is "3 business days before the
# 25th") is fine: being a day or two off changes a ~30-90 day denominator by ~3%.
#
#            listed contract months          months before   day of
#                                            delivery month  month
EXPIRY_RULES = {
    "CL": (list(range(1, 13)),               1,              21),  # NYMEX WTI: ~3 bd before 25th of prior month
    "CO": (list(range(1, 13)),               2,              31),  # ICE Brent: last bd of 2nd month prior
    "NG": (list(range(1, 13)),               1,              28),  # NYMEX gas: 3 bd before 1st of month
    "HO": (list(range(1, 13)),               1,              31),  # NYMEX heating oil: last bd of prior month
    "GC": ([2, 4, 6, 8, 10, 12],             0,              27),  # COMEX gold: 3rd-last bd of month
    "SI": ([3, 5, 7, 9, 12],                 0,              27),  # COMEX silver
    "HG": ([3, 5, 7, 9, 12],                 0,              27),  # COMEX copper
    "C":  ([3, 5, 7, 9, 12],                 0,              14),  # CBOT corn: bd before 15th
    "W":  ([3, 5, 7, 9, 12],                 0,              14),  # CBOT wheat
    "S":  ([1, 3, 5, 7, 8, 9, 11],           0,              14),  # CBOT soybeans
    "SB": ([3, 5, 7, 10],                    1,              31),  # ICE sugar #11: last bd of prior month
    "KC": ([3, 5, 7, 9, 12],                 0,              19),  # ICE coffee: ~8 bd before month end
}

# ---------------------------------------------------------------------------
# Strategy specification (frozen - mirrors README section 3)
# ---------------------------------------------------------------------------
BASE = dict(
    # Signal: annualised roll yield between the 1st and 2nd contracts.
    # WHY front two: the front of the curve reflects TODAY's scarcity most directly,
    # which is the thing the theory of storage says is priced.
    signal="carry_12",          # alternatives: "carry_23" (2nd vs 3rd), "carry_12_sa" (seasonally adjusted),
                                #               "carry_12_rel" (vs own 5-yr average)
    # Selection: long top 3, short bottom 3 of 12 (top / bottom quartile).
    # WHY: enough names per leg to diversify single-commodity noise, few enough
    # that the signal is still "the most extreme" carry, not the average.
    n_long=3,
    n_short=3,
    # Rebalance monthly, on the last trading day.
    # WHY: inventories and curve shapes change over weeks, not days, so trading
    # more often mostly adds cost. Monthly also matches the roll cycle.
    rebalance="M",              # alternative: "W" (weekly)
    # Within each leg, weight by 1 / (60-day realised volatility).
    # WHY: natural gas moves ~3-5x more than gold. Equal dollars would make this
    # an accidental natural-gas strategy. Inverse vol = roughly equal risk per name.
    weighting="inverse_vol",    # alternative: "equal"
    vol_lookback=60,            # trading days (~3 months): recent enough to react, long enough to be stable
    # Portfolio volatility target, scaled at each rebalance using the trailing
    # covariance of the positions actually chosen (ex-ante, no look-ahead).
    # WHY: makes results comparable across time (2008 and 2017 are not different
    # strategies just because markets were calmer) and makes drawdowns interpretable.
    vol_target=0.10,            # None switches targeting off
    # Leverage cap on gross exposure.
    # WHY: in very calm markets the vol target would otherwise lever up hard,
    # which is exactly when a crash does the most damage.
    max_gross=2.0,
    # Hold the 2nd generic contract.
    # WHY: avoids the delivery month, where liquidity dries up and prices can do
    # strange things - e.g. the WTI front contract settled at -$37.63 on 20 Apr 2020.
    held="gen2",                # alternative: "gen1"
    # Trading costs, in bps of notional traded, from config/universe.csv.
    # Charged on (a) rebalancing turnover and (b) every roll of a held contract
    # (close + reopen = 2x the position). WHY conservative: if the strategy only
    # works with cheap assumed execution, it doesn't really work.
    cost_multiplier=1.0,
    exclude=(),                 # sector-exclusion robustness tests drop these roots
)

# ---------------------------------------------------------------------------
# Analysis settings (fixed before results)
# ---------------------------------------------------------------------------
# H4 regime: a month is "high volatility" if the average 60-day realised vol of the
# 12 commodities at the START of the month is above its full-sample median.
# WHY: decided in advance, one rule only, so it cannot be tuned to make H4 "work".
REGIME_VOL_LOOKBACK = 60

# Pre/post 2014: the build guide expected shale to change energy curves from the mid-2010s.
# (Our data: energy curves were backwardated MORE often after 2014 - see the report.)
SPLIT_DATE = "2014-01-01"
SUB_PERIODS = [
    ("2005-2009", "2005-01-01", "2009-12-31"),
    ("2010-2014", "2010-01-01", "2014-12-31"),
    ("2015-2019", "2015-01-01", "2019-12-31"),
    ("2020-2026", "2020-01-01", "2026-12-31"),
]
STRESS_WINDOWS = [
    ("GFC: Oct-Dec 2008", "2008-10-01", "2008-12-31"),
    ("COVID / negative WTI: Mar-Apr 2020", "2020-03-01", "2020-04-30"),
    ("Ukraine energy shock: Feb-Jun 2022", "2022-02-01", "2022-06-30"),
]

# Seasonal adjustment needs this many past years of the same calendar month.
SEASONAL_MIN_YEARS = 3

# Trend benchmark (Step 37): 12-month time-series momentum.
TREND_LOOKBACK = 252
