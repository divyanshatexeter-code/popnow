"""Chart and Excel workbook for the month-by-month re-run (needs outputs/hindcast/).

    python scripts/hindcast_report.py [FOLDER_FOR_WORKBOOK]
"""
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

OUT = "outputs/hindcast"
INK, MUTED, GRID = "#191919", "#5f5f5f", "#e4e4e4"
TRACK = {"recent": ("#257de0", "Starting from the latest 30 June"),
         "published": ("#f47230", "Starting from the latest figure published by then")}
PILOTS = {"test_valley": "Test Valley", "brighton_hove": "Brighton and Hove"}


def pilot_tables():
    """v1 district model: monthly totals by track, and the June match."""
    monthly, match = [], []
    for key, name in PILOTS.items():
        t = pd.read_csv(f"{OUT}/v1_{key}_total.csv")
        a = pd.read_csv(f"{OUT}/v1_{key}_june_areas.csv")
        for track, lo in (("recent", 1), ("published", 18)):
            pick = lambda x: x[x.months_ahead.between(lo, lo + 11)]
            m = pick(t).assign(district=name, track=track)
            monthly.append(m)
            for month, g in pick(a).groupby("month"):
                tot = m[m.month == month].iloc[0]
                off = g.actual.sum()
                match.append(dict(district=name, track=track, month=month, months_ahead=g.months_ahead.iloc[0],
                                  estimate=tot.pred, lo90=tot.lo90, hi90=tot.hi90, official=off,
                                  gap_pct=(tot.pred / off - 1) * 100,
                                  area_error_pct=((g.pred / g.actual - 1).abs() * 100).mean(),
                                  area_error_frozen_pct=((g.frozen / g.actual - 1).abs() * 100).mean(),
                                  official_in_range=tot.lo90 <= off <= tot.hi90))
    return pd.concat(monthly), pd.DataFrame(match)


def chart(n):
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10})
    fig, axes = plt.subplots(2, 2, figsize=(11, 7.4), sharex=True)
    for ax, nation in zip(axes.flat, ["England", "Scotland", "Wales", "Northern Ireland"]):
        x = n[n.nation == nation]
        for track, (color, label) in TRACK.items():
            t = x[x.track == track]
            ax.plot(pd.PeriodIndex(t.month, freq="M").to_timestamp("M"), t.pred / 1e6, color=color, lw=2, label=label)
        o = x[x.official.notna()].drop_duplicates("month")
        ax.scatter(pd.PeriodIndex(o.month, freq="M").to_timestamp("M"), o.official / 1e6, s=52, color=INK, zorder=5,
                   edgecolor="white", linewidth=1.5, label="Official figure")
        ax.set_title(nation, loc="left", color=INK, fontweight="bold", fontsize=11)
        ax.grid(axis="y", color=GRID, lw=0.8)
        ax.spines[["top", "right", "left"]].set_visible(False)
        ax.spines["bottom"].set_color(GRID)
        ax.tick_params(length=0, colors=MUTED)
        ax.margins(x=0.02)
    fig.suptitle("popnow re-run month by month: it fell behind the growth of 2022 to 2023, then caught up",
                 x=0.045, ha="left", color=INK, fontsize=13, fontweight="bold")
    fig.text(0.045, 0.918, "Residents, millions. Each panel has its own scale, which does not start at zero.", color=MUTED)
    h, l = axes[0, 0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower left", bbox_to_anchor=(0.035, 0.0), ncol=3, frameon=False, labelcolor=INK)
    fig.tight_layout(rect=(0.02, 0.05, 1, 0.91))
    fig.savefig(f"{OUT}/fig_hindcast_nations.png", dpi=150)


def workbook(folder, n, monthly, match):
    a = pd.read_csv(f"{OUT}/uk_match_areas.csv")
    d = pd.read_csv(f"{OUT}/uk_match_districts.csv")
    keys = ["track", "nation", "month", "months_ahead"]
    by = a[keys + ["n", "mape", "mape_frozen", "total_err", "coverage90"]].merge(
        d[keys + ["mape", "coverage90"]], on=keys, suffixes=("", "_council"))
    by = by.set_axis(["Track", "Nation", "Matched month", "Months ahead", "Small areas",
                      "Average small-area error %", "Error if last figure kept %", "National total gap %",
                      "Small areas inside 90% range %", "Average council error %", "Councils inside 90% range %"], axis=1)
    dm = pd.read_csv(f"{OUT}/uk_monthly_districts.csv.gz")
    notes = pd.DataFrame({"How to read this workbook": [
        "Every month from March 2021 to December 2026, estimated using only figures dated before it.",
        "Track 'recent': starts from the latest 30 June before the month (1 to 12 months ahead).",
        "Track 'published': starts from the latest figure that would have been out by then, assuming 2026 release "
        "delays (18 months; 27 in Scotland). Closest to real use.",
        "Official small-area figures exist only for 30 June each year, and Census day (21 March 2021) in England and Wales.",
        "Rows marked 'estimate only' cannot be checked against anything official.",
        "The official series is today's revised version, so real errors at the time would have been larger.",
        "UK sheets: all usual residents. Pilot sheets: the detailed model, household residents only.",
        "Northern Ireland starts later: its current small-area series begins in mid-2021."]})
    with pd.ExcelWriter(f"{folder}/popnow_month_by_month_2021_2026.xlsx", engine="openpyxl") as w:
        for name, t in (("Read me", notes), ("Match by year", by.round(2)), ("Nations monthly", n.round(2)),
                        ("Councils monthly", dm), ("Pilots match", match.round(2)), ("Pilots monthly", monthly.round(0))):
            t.to_excel(w, sheet_name=name, index=False)
            ws = w.sheets[name]
            ws.freeze_panes = "A2"
            for col in ws.iter_cols(1, ws.max_column, 1, min(ws.max_row, 60)):
                ws.column_dimensions[col[0].column_letter].width = min(110, max(len(str(c.value or "")) for c in col) + 2)
            if name != "Read me":
                ws.auto_filter.ref = ws.dimensions


if __name__ == "__main__":
    N = pd.read_csv(f"{OUT}/uk_monthly_nations.csv")
    chart(N)
    mon, mat = pilot_tables()
    mat.round(3).to_csv(f"{OUT}/v1_match.csv", index=False)
    print(mat.round(2).to_string())
    if len(sys.argv) > 1:
        os.makedirs(sys.argv[1], exist_ok=True)
        workbook(sys.argv[1], N, mon, mat)
