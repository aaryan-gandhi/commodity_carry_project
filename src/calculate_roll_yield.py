"""
Step 14-15: daily annualised roll yield for every commodity.

    roll_yield = (F1 / F2 - 1) * (365 / days_between_expiries)

Step 15 update (Dec 2026): the denominator now uses the ACTUAL days between the
1st and 2nd contracts' expiries (src/data.py, exchange calendar checked against
Bloomberg's LAST_TRADEABLE_DT), instead of a flat 30 days for energy/metals and
60 for agriculturals. The flat version was badly wrong for gold (61 days),
silver and copper (62-91 days) and sugar (up to 152 days). Because the strategy
RANKS commodities, those errors moved names in and out of the top/bottom three.

The manual WTI check in step_14_note.txt still holds: on 2005-01-04 the calendar
gives 31 days between CL1 and CL2 (Feb vs Mar 2005 contracts), so the value is
(43.91 / 44.08 - 1) * 365 / 31 = -4.54% instead of -4.69% with the flat 30.
"""
import pandas as pd

from carry_signal import carry
from config import DATA_PROCESSED
from data import load_panels

OUTPUT_PATH = DATA_PROCESSED / "daily_roll_yield.csv"
QC_OUTPUT_PATH = DATA_PROCESSED / "daily_roll_yield_summary.csv"


def create_summary(roll_yield, days):
    return pd.DataFrame({
        "observations": roll_yield.count(),
        "missing_values": roll_yield.isna().sum(),
        "median_days_between_contracts": days.median(),
        "mean_annualized_roll_yield": roll_yield.mean(),
        "median_annualized_roll_yield": roll_yield.median(),
        "min_annualized_roll_yield": roll_yield.min(),
        "max_annualized_roll_yield": roll_yield.max(),
    })


def main():
    c12, _, d12, _ = carry(load_panels())
    c12.reset_index().to_csv(OUTPUT_PATH, index=False)
    summary = create_summary(c12, d12)
    summary.to_csv(QC_OUTPUT_PATH)
    return summary


if __name__ == "__main__":
    print(main().round(4))
    print(f"\nSaved {OUTPUT_PATH} and {QC_OUTPUT_PATH}")
