"""plots.py - the chart set for the report and slides (Step 32 + hypothesis charts)."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from config import NAMES, OUTPUT_FIGURES

BLUE, ORANGE, AQUA, GREY = "#257de0", "#f47230", "#00b894", "#9a9a9a"
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"

plt.rcParams.update({
    "figure.dpi": 150, "savefig.dpi": 150, "font.size": 10, "axes.titlesize": 12,
    "axes.titleweight": "bold", "axes.titlelocation": "left", "axes.edgecolor": GRID,
    "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2, "axes.grid": True,
    "grid.color": GRID, "grid.linewidth": 0.8, "axes.spines.top": False, "axes.spines.right": False,
    "legend.frameon": False, "axes.axisbelow": True, "text.color": INK, "lines.linewidth": 2,
})


def _save(fig, name, note=None):
    if note:
        fig.text(0.01, 0.005, note, fontsize=8, color=INK2, ha="left", va="bottom")
    fig.tight_layout(rect=(0, 0.03 if note else 0, 1, 1))
    OUTPUT_FIGURES.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUTPUT_FIGURES / name)
    plt.close(fig)


def pct(ax, axis="y", decimals=0):
    from matplotlib.ticker import PercentFormatter
    (ax.yaxis if axis == "y" else ax.xaxis).set_major_formatter(PercentFormatter(1.0, decimals=decimals))


def curve_examples(ctx):
    """Fig 1: what backwardation and contango look like on two famous dates."""
    from data import generic_expiries
    fig, ax = plt.subplots(figsize=(8, 4.2))
    for t, date, color, label in [("CO", "2022-06-30", BLUE, "Brent, 30 Jun 2022: backwardation (supply scarce)"),
                                  ("CL", "2020-04-30", ORANGE, "WTI, 30 Apr 2020: contango (storage full)")]:
        d = pd.Timestamp(date)
        px = [ctx.panels[k][t].loc[d] for k in (1, 2, 3)]
        ex = generic_expiries(pd.DatetimeIndex([d]), t).iloc[0]
        x = [(ex[f"exp{k}"] - d).days for k in (1, 2, 3)]
        y = np.array(px) / px[0] * 100
        ax.plot(x, y, marker="o", markersize=8, color=color, label=label)
        off = (-10, 8) if t == "CL" else (4, -24)
        for xi, yi, k in zip(x, y, (1, 2, 3)):
            ax.annotate(f"contract {k}: ${px[k-1]:.2f}", (xi, yi), textcoords="offset points", xytext=off,
                        fontsize=8, color=INK2, ha="right" if t == "CL" else "left")
    ax.axhline(100, color=GREY, lw=1)
    ax.set_xlabel("Days until the contract expires")
    ax.set_ylabel("Price, front contract = 100")
    ax.set_title("The futures curve: same commodity, different delivery dates")
    ax.set_xlim(-12, 95)
    ax.legend(loc="upper left")
    _save(fig, "fig01_curve_examples.png")


def carry_vs_return(table):
    """Fig 2: long-only, per commodity - the escalator explains a lot of the return."""
    fig, ax = plt.subplots(figsize=(7.5, 5))
    x, y = table["avg_carry_part_ann"], table["avg_total_return_ann"]
    ax.scatter(x, y, s=70, color=BLUE, edgecolor="white", linewidth=2, zorder=3)
    offsets = {"GC": (-8, 4, "right"), "SI": (6, 6, "left"), "HO": (-8, -2, "right"), "S": (6, 2, "left"),
               "CO": (6, -6, "left"), "HG": (6, 4, "left"), "KC": (-8, 2, "right"), "C": (6, -8, "left")}
    for t in table.index:
        dx, dy, ha = offsets.get(t, (6, 4, "left"))
        ax.annotate(NAMES[t], (x[t], y[t]), textcoords="offset points", xytext=(dx, dy), fontsize=8, color=INK2, ha=ha)
    lim = [min(x.min(), y.min()) - 0.03, max(x.max(), y.max()) + 0.03]
    ax.plot(lim, lim, color=GREY, lw=1, ls="--")
    ax.text(lim[1], lim[1], " return = carry", color=INK2, fontsize=8, va="bottom", ha="right")
    ax.axhline(0, color=GREY, lw=0.8); ax.axvline(0, color=GREY, lw=0.8)
    pct(ax, "y"); pct(ax, "x")
    ax.set_xlabel("Average carry earned per year (curve shape only)")
    ax.set_ylabel("Average total return per year (holding contract 2)")
    ax.set_title("Commodities stuck in contango lost money, 2005-2026")
    _save(fig, "fig02_carry_vs_return_by_commodity.png", "Long-only, one commodity at a time. Natural gas: prices roughly flat, but -27%/yr lost to rolling down a contango curve.")


def equity_curves(series):
    """Fig 3: growth of $1, log scale."""
    fig, ax = plt.subplots(figsize=(9, 4.6))
    for (name, m), c in zip(series.items(), [BLUE, ORANGE, AQUA]):
        s = m.copy(); s.index = s.index.to_timestamp("M")
        w = (1 + s).cumprod()
        ax.plot(w.index, w.values, color=c, label=name)
        ax.annotate(f"{name}  ${w.iloc[-1]:.2f}", (w.index[-1], w.iloc[-1]), xytext=(4, 0), textcoords="offset points", fontsize=8, color=INK2, va="center")
    ax.set_yscale("log")
    from matplotlib.ticker import FixedLocator, FuncFormatter, NullLocator
    ax.yaxis.set_major_locator(FixedLocator([0.5, 0.75, 1, 1.5, 2, 3]))
    ax.yaxis.set_minor_locator(NullLocator())
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"${v:g}"))
    ax.axvline(pd.Timestamp("2014-01-01"), color=GREY, lw=1, ls="--")
    ax.text(pd.Timestamp("2014-03-01"), ax.get_ylim()[1] * 0.92, "2014: oil collapse begins; carry stops paying", fontsize=8, color=INK2)
    ax.set_ylabel("Growth of $1 (log scale)")
    ax.set_title("Carry worked until 2014, then gave it back")
    ax.legend(loc="upper left")
    ax.set_xlim(right=ax.get_xlim()[1] + 900)
    _save(fig, "fig03_equity_curves.png", "Carry and trend: long-short, 10% vol target, after costs. Equal-weight: long all 12, after costs.")


def drawdowns(series):
    fig, ax = plt.subplots(figsize=(9, 3.6))
    for (name, m), c in zip(series.items(), [BLUE, ORANGE]):
        s = m.copy(); s.index = s.index.to_timestamp("M")
        w = (1 + s).cumprod(); dd = w / w.cummax() - 1
        ax.plot(dd.index, dd.values, color=c, label=name, lw=1.6)
    pct(ax); ax.set_ylabel("Below previous peak")
    ax.set_title("Drawdowns: carry's long slide from 2014 to 2022")
    ax.legend(loc="lower left")
    _save(fig, "fig04_drawdowns.png")


def rolling_sharpe(series, window=36):
    fig, ax = plt.subplots(figsize=(9, 3.6))
    for (name, m), c in zip(series.items(), [BLUE, AQUA]):
        s = m.copy(); s.index = s.index.to_timestamp("M")
        rs = s.rolling(window).mean() / s.rolling(window).std() * np.sqrt(12)
        ax.plot(rs.index, rs.values, color=c, label=name)
    ax.axhline(0, color=GREY, lw=1)
    ax.set_ylabel("Sharpe ratio")
    ax.set_title(f"Rolling {window}-month Sharpe ratio")
    ax.legend(loc="upper right")
    _save(fig, "fig05_rolling_sharpe.png", "36 months rather than 12: a 12-month Sharpe on a ~0.3 Sharpe strategy is mostly noise.")


def decomposition_chart(decomp):
    """Fig 6 (H2): the escalator earned money; price moves took most of it back."""
    fig, ax = plt.subplots(figsize=(9, 4.4))
    d = decomp.copy(); d.index = pd.to_datetime(d.index)
    for col, c, lab in [("carry_part", BLUE, "Carry (escalator) earned"), ("price_part", ORANGE, "Price moves"), ("total", INK, "Total, before costs")]:
        cum = d[col].cumsum()
        ax.plot(cum.index, cum.values, color=c, label=lab, lw=2.2 if col == "total" else 2)
        ax.annotate(f"{cum.iloc[-1]:+.0%}", (cum.index[-1], cum.iloc[-1]), xytext=(4, 0), textcoords="offset points", fontsize=9, color=INK2, va="center")
    ax.axhline(0, color=GREY, lw=1)
    pct(ax); ax.set_ylabel("Cumulative log return")
    ax.set_title("H2: where the strategy's return came from")
    ax.legend(loc="upper left")
    _save(fig, "fig06_return_decomposition.png", "Carry = return if every curve had kept its shape. Price = everything else. Portfolio weights, before costs.")


def spread_chart(table):
    fig, ax = plt.subplots(figsize=(6.5, 3.8))
    labels = [f"{i}\n(gap {v:.0%})" for i, v in zip(table.index, table["avg_spread_ann"])]
    bars = ax.bar(labels, table["avg_next_month_return_ann"], color=BLUE, width=0.55)
    for b, v in zip(bars, table["avg_next_month_return_ann"]):
        ax.text(b.get_x() + b.get_width() / 2, v, f"{v:+.1%}", ha="center", va="bottom" if v >= 0 else "top", fontsize=9)
    ax.axhline(0, color=GREY, lw=1)
    pct(ax, decimals=1); ax.set_ylabel("Next-month return, annualised")
    ax.set_title("H3: a wider carry gap did not pay more")
    _save(fig, "fig07_carry_spread_terciles.png", "Months split into thirds by the carry gap between our 3 longs and 3 shorts.")


def regime_chart(regime_table):
    fig, ax = plt.subplots(figsize=(6.5, 3.8))
    strat = ["carry strategy", "equal-weight long-only"]
    x = np.arange(2); wdt = 0.36
    for i, (reg, c) in enumerate([("low vol", GREY), ("high vol", BLUE)]):
        vals = [regime_table.loc[(s, reg), "sharpe"] for s in strat]
        bars = ax.bar(x + (i - 0.5) * wdt, vals, wdt - 0.03, color=c, label=f"{reg} going in")
        for b, v in zip(bars, vals):
            ax.text(b.get_x() + b.get_width() / 2, v, f"{v:.2f}", ha="center", va="bottom" if v >= 0 else "top", fontsize=9)
    ax.set_xticks(x, ["Carry strategy", "Equal-weight long-only"])
    ax.axhline(0, color=GREY, lw=1); ax.set_ylabel("Sharpe ratio")
    ax.set_title("H4: carry was paid when risk was visible")
    ax.legend(loc="upper right")
    _save(fig, "fig08_vol_regimes.png", "Regime = average 60-day vol of the 12 commodities at the start of the month vs its median.")


def sensitivity_chart(sens):
    s = sens["sharpe"].astype(float).sort_values()
    fig, ax = plt.subplots(figsize=(8, 5))
    colors = [INK if i == "Base case (as specified)" else BLUE for i in s.index]
    ax.barh(s.index, s.values, color=colors, height=0.6)
    for i, v in enumerate(s.values):
        ax.text(v, i, f" {v:.2f}" if v >= 0 else f"{v:.2f} ", va="center", ha="left" if v >= 0 else "right", fontsize=8)
    ax.axvline(0, color=GREY, lw=1)
    ax.set_xlabel("Sharpe ratio, after costs")
    ax.set_title("Sensitivity: every variant we tested")
    _save(fig, "fig09_sensitivity.png", "Base case in black. All variants reported, including the ones that look worse.")


def contribution_chart(contrib):
    c = contrib.sort_values("total_ann")
    fig, ax = plt.subplots(figsize=(8, 5))
    y = np.arange(len(c))
    ax.barh(y, c["from_long_positions_ann"], color=BLUE, height=0.6, label="from long positions")
    ax.barh(y, c["from_short_positions_ann"], left=np.where(c["from_short_positions_ann"] * c["from_long_positions_ann"] > 0, c["from_long_positions_ann"], 0),
            color=ORANGE, height=0.6, label="from short positions")
    ax.scatter(c["total_ann"], y, color=INK, s=18, zorder=3, label="net")
    ax.set_yticks(y, [NAMES[t] for t in c.index])
    ax.axvline(0, color=GREY, lw=1)
    pct(ax, "x", 1); ax.set_xlabel("Average P&L per year, before costs")
    ax.set_title("Which commodities drove the result")
    ax.legend(loc="lower right")
    _save(fig, "fig10_contribution_by_commodity.png")


def seasonality_chart(ctx):
    """Fig 11 (why Step 14b exists): gas and heating oil curves follow the calendar."""
    m = ctx.c12.reindex(ctx.month_ends)
    fig, ax = plt.subplots(figsize=(8, 3.8))
    for t, c in [("NG", ORANGE), ("HO", BLUE), ("CL", GREY)]:
        by = m[t].clip(-2, 2).groupby(m.index.month).median()
        ax.plot(by.index, by.values, marker="o", markersize=6, color=c, label=NAMES[t])
    ax.axhline(0, color=GREY, lw=1)
    ax.set_xticks(range(1, 13), ["J", "F", "M", "A", "M", "J", "J", "A", "S", "O", "N", "D"])
    pct(ax); ax.set_ylabel("Median carry, annualised")
    ax.set_title("Seasonal curves: gas looks 'scarce' every autumn")
    ax.legend(loc="lower left")
    _save(fig, "fig11_seasonality.png", "Median month-end carry by calendar month, 2005-2026. WTI (grey) has no strong seasonal pattern.")


def gold_rates(ctx):
    """
    Fig 12: gold's curve slope is basically the interest rate.
    Gold is cheap to store and nobody urgently needs a bar today, so its contango
    is ~ the cost of financing it. That is why gold almost never ranks as
    'scarce' - and why Richard suggested judging gold's carry against rates.
    """
    g = -ctx.c12["GC"].reindex(ctx.month_ends)
    g = g.rolling(3, min_periods=1).median()
    fig, ax = plt.subplots(figsize=(9, 3.8))
    ax.plot(g.index, g.values, color=BLUE)
    ax.axhline(0, color=GREY, lw=1)
    for a, b, lab in [("2009-01-01", "2015-12-01", "US rates near zero"), ("2020-04-01", "2022-03-01", "near zero again"),
                      ("2023-01-01", "2024-09-01", "rates ~5%")]:
        ax.axvspan(pd.Timestamp(a), pd.Timestamp(b), color=GRID, alpha=0.6, lw=0)
        ax.text(pd.Timestamp(a), ax.get_ylim()[1] * 0.92, " " + lab, fontsize=8, color=INK2)
    pct(ax, decimals=0)
    ax.set_ylabel("Gold contango, annualised")
    ax.set_title("Gold's curve tracks interest rates, not scarcity")
    _save(fig, "fig12_gold_contango_vs_rates.png", "Annualised gap between gold's 1st and 2nd contracts (3-month median). Rate periods shaded for orientation.")
