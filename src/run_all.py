"""
run_all.py - rebuild every number and chart in the report from the processed data.

    python src/run_all.py

Writes output/tables/*.csv, output/figures/*.png and output/results_summary.json.
Takes about 30 seconds.
"""
import json
import warnings

import pandas as pd

import analysis as an
import calculate_roll_yield
import backtest as bt
import plots
from config import OUTPUT_TABLES, ROOT
from data import check_snapshot, validate_calendar

warnings.filterwarnings("ignore")


def save(df, name, index=True):
    OUTPUT_TABLES.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUTPUT_TABLES / name, index=index)


def main():
    print("Loading data and building context ...")
    ctx = bt.Context()

    # ---- data checks (Steps 7, 11, 15) ----
    save(check_snapshot(), "00_calendar_vs_bloomberg_expiries.csv", index=False)
    save(validate_calendar(ctx.panels), "00_calendar_roll_check.csv")
    d12 = ctx.d12.reindex(ctx.month_ends)
    save(pd.DataFrame({"old_step15_assumption_days": {t: 30 if t in ["CL", "CO", "NG", "HO", "GC", "SI", "HG"] else 60 for t in d12},
                       "actual_median_days": d12.median(), "actual_min_days": d12.min(), "actual_max_days": d12.max()}),
         "01_days_between_contracts.csv")
    # Step 14 output, now with real day counts (replaces the flat 30/60-day version)
    calculate_roll_yield.main()

    # ---- strategies ----
    print("Running strategies ...")
    res = bt.run_carry(ctx)
    ew = bt.run_equal_weight_long(ctx)
    tr = bt.run_trend(ctx)
    monthly = {"Carry strategy": res["monthly"], "Equal-weight long-only": ew["monthly"], "Trend (12m momentum)": tr["monthly"]}

    stat = an.stat_table({"Carry strategy (after costs)": res["monthly"], "Carry strategy (before costs)": res["monthly_gross"],
                          "Equal-weight long-only": ew["monthly"], "Trend (12m momentum)": tr["monthly"]})
    save(stat, "10_performance_stats.csv")
    pd.DataFrame({k: an.to_ts(v) for k, v in monthly.items()}).to_csv(OUTPUT_TABLES / "11_monthly_returns.csv")
    save(res["weights"], "12_carry_weights_at_rebalance.csv")
    save(an.commodity_contribution(ctx, res), "13_contribution_by_commodity.csv")
    save(an.correlations(monthly), "14_correlations.csv")

    # ---- hypotheses ----
    print("Testing hypotheses ...")
    decomp = an.decomposition(ctx, res)
    save(decomp, "20_H2_portfolio_return_decomposition_monthly.csv")
    by_comm = an.commodity_carry_vs_return(ctx)
    save(by_comm, "21_H2_carry_vs_return_by_commodity.csv")
    reg = an.carry_regression(ctx)
    save(reg, "22_H2_carry_regression.csv", index=False)
    spread_tab, spread_fit, _ = an.spread_test(res)
    save(spread_tab, "23_H3_carry_spread_terciles.csv")
    regime_tab, _ = an.regime_test(ctx, res, ew["monthly"])
    save(regime_tab, "24_H4_vol_regimes.csv")

    # ---- validation ----
    print("Validation and sensitivity (13 variants) ...")
    sub = an.subperiods(monthly)
    save(sub, "30_subperiods.csv")
    sens, runs = an.sensitivity(ctx)
    save(sens, "31_sensitivity.csv")
    stress = an.stress(ctx, res, ew)
    save(stress, "32_stress_windows.csv", index=False)
    save(an.april_2020(ctx, res), "33_april_2020_wti.csv")

    # ---- charts ----
    print("Charts ...")
    plots.curve_examples(ctx)
    plots.carry_vs_return(by_comm)
    plots.equity_curves(monthly)
    plots.drawdowns({"Carry strategy": res["monthly"], "Equal-weight long-only": ew["monthly"]})
    plots.rolling_sharpe({"Carry strategy": res["monthly"], "Trend (12m momentum)": tr["monthly"]})
    plots.decomposition_chart(decomp)
    plots.spread_chart(spread_tab)
    plots.regime_chart(regime_tab)
    plots.sensitivity_chart(sens)
    plots.contribution_chart(an.commodity_contribution(ctx, res))
    plots.seasonality_chart(ctx)
    plots.gold_rates(ctx)

    # ---- headline numbers for the write-up ----
    s = stat.loc["Carry strategy (after costs)"]
    g = stat.loc["Carry strategy (before costs)"]
    summary = {
        "sample": f"{res['monthly'].index[0]} to {res['monthly'].index[-1]}",
        "carry_net": {k: float(s[k]) for k in ["ann_return", "ann_vol", "sharpe", "max_drawdown", "t_stat_mean", "skew", "worst_month"]},
        "carry_gross": {k: float(g[k]) for k in ["ann_return", "sharpe", "t_stat_mean"]},
        "costs_per_year": float(res["daily_costs"].sum() / (len(res["monthly"]) / 12)),
        "decomposition_ann": {k: float(v) for k, v in (decomp.mean() * 12).items()},
        "regression": reg.to_dict(orient="records"),
        "spread_fit": spread_fit,
        "pre_post_2014_sharpe": {p: float(sub.loc[(p, "Carry strategy"), "sharpe"]) for p in ["pre-2014", "post-2014"]},
        "corr_carry_trend": float(an.correlations(monthly).loc["Carry strategy", "Trend (12m momentum)"]),
    }
    (ROOT / "output" / "results_summary.json").write_text(json.dumps(summary, indent=2, default=str))
    print(json.dumps(summary, indent=2, default=str))
    print("\nDone. Tables in output/tables, charts in output/figures.")


if __name__ == "__main__":
    main()
