"""Figures for the v1 write-up, from outputs/v1/. Run after scripts/run_v1.py."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

OUT = "outputs/v1"
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"
BLUE, ORANGE = "#257de0", "#f47230"
plt.rcParams.update({"font.size": 10, "axes.edgecolor": GRID, "axes.labelcolor": INK2,
                     "xtick.color": INK2, "ytick.color": INK2, "axes.spines.top": False,
                     "axes.spines.right": False})


def fig_backtest():
    s = pd.read_csv(f"{OUT}/backtest_scores.csv").query("horizon == 1")
    methods = [("frozen", "Frozen\nfigure"), ("district", "District\ngrowth"),
               ("own_trend", "Own trend"), ("bayes", "v0 Bayes"), ("v1", "v1 with\nnew homes")]
    x = np.arange(len(methods))
    w = 0.36
    fig, ax = plt.subplots(figsize=(7.5, 4))
    for k, (grp, col, lab) in enumerate([("established", BLUE, "Established areas (62)"),
                                         ("high_growth", ORANGE, "High-growth areas (19)")]):
        vals = [s.query("method == @m and group == @grp").mape.iloc[0] for m, _ in methods]
        bars = ax.bar(x + (k - 0.5) * (w + 0.02), vals, w, color=col, label=lab)
        b = bars[-1]  # label only the v1 bars
        ax.annotate(f"{vals[-1]:.1f}%", (b.get_x() + b.get_width() / 2, b.get_height()),
                    xytext=(0, 3), textcoords="offset points", ha="center", color=INK, fontsize=9)
    ax.set_xticks(x, [lab for _, lab in methods])
    ax.set_ylabel("Mean absolute error, 1 year ahead (%)")
    ax.yaxis.grid(True, color=GRID); ax.set_axisbelow(True)
    ax.set_ylim(0, 7)
    ax.legend(frameon=False, loc="upper right", ncol=2)
    ax.set_title("Test Valley back-test 2016-2025: error by method", loc="left", color=INK)
    fig.tight_layout(); fig.savefig(f"{OUT}/fig_v1_backtest.png", dpi=150)


def fig_nowcast():
    m = pd.read_csv(f"{OUT}/monthly_nowcast_district.csv")
    x = np.arange(len(m))
    p0 = int(np.argmax((m.status == "provisional").values))  # first provisional month
    fig, ax = plt.subplots(figsize=(7.5, 4))
    ax.fill_between(x, m.household_lo90, m.household_hi90, color=BLUE, alpha=0.18, lw=0,
                    label="90% range")
    ax.plot(x[:p0], m.household_central[:p0], color=BLUE, lw=2, label="Central estimate")
    ax.plot(x[p0 - 1:], m.household_central[p0 - 1:], color=BLUE, lw=2, ls="--",
            label="Provisional (latest 5 months)")
    ax.set_xticks(x[::3], m.month[::3], rotation=45)
    ax.set_ylabel("Household residents")
    ax.yaxis.grid(True, color=GRID); ax.set_axisbelow(True)
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:,.0f}"))
    ax.legend(frameon=False, loc="upper left")
    ax.set_title("Test Valley household residents, monthly (v1)", loc="left", color=INK)
    fig.tight_layout(); fig.savefig(f"{OUT}/fig_v1_monthly_nowcast.png", dpi=150)


if __name__ == "__main__":
    fig_backtest()
    fig_nowcast()
