"""Run the whole public-data pipeline and write results to outputs/."""
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from src import occupancy_model as occ
from src import nowcast_backtest as nb

DATA = "data/raw/test_valley_lsoa.csv"
OUT = "outputs"
os.makedirs(OUT, exist_ok=True)

# Layer C: people per home
occ_summary, cv, ratios, local = occ.run(DATA, OUT)

# Back-test and monthly nowcast
P = nb.load(DATA)
bt = nb.backtest(P)
bt.to_csv(f"{OUT}/backtest_detail.csv", index=False)
score = (bt.groupby("horizon")[["frozen_ape", "district_ape", "own_trend_ape", "bayes_ape"]]
         .agg(["mean", lambda s: s.quantile(0.9)]).round(2))
score.columns = [f"{a}_{'mean' if b == 'mean' else 'p90'}" for a, b in score.columns]
cov = bt.assign(inside=(bt.actual >= bt.bayes_lo90) & (bt.actual <= bt.bayes_hi90)) \
        .groupby("horizon").inside.mean().round(3)
score["bayes_coverage90"] = cov
score.to_csv(f"{OUT}/backtest_scores.csv")
monthly, lsoa_dec = nb.monthly_nowcast(P)
monthly.to_csv(f"{OUT}/monthly_nowcast_district.csv", index=False)
lsoa_dec.to_csv(f"{OUT}/lsoa_nowcast_dec2026.csv", index=False)
frozen = nb.frozen_since_census(P)
frozen.to_csv(f"{OUT}/frozen_since_2011.csv", index=False)

summary = dict(occupancy=occ_summary,
               backtest=score.reset_index().to_dict(orient="records"),
               frozen_since_2011_latest=frozen.iloc[-1].to_dict(),
               dec2026=monthly.iloc[-1].to_dict())
json.dump(summary, open(f"{OUT}/summary.json", "w"), indent=2, default=float)

# Figures
fig, ax = plt.subplots(figsize=(7, 4))
ax.plot(frozen.year, frozen.district_gap, marker="o", color="#2a6f97")
ax.axhline(0, color="#888", lw=0.8)
ax.set_title("Test Valley: published population minus a figure frozen at 2011")
ax.set_ylabel("people"); ax.set_xlabel("mid-year")
fig.tight_layout(); fig.savefig(f"{OUT}/fig1_frozen_gap.png", dpi=150)

fig, ax = plt.subplots(figsize=(7, 4))
h1 = score.loc[1]
names = ["frozen", "district", "own_trend", "bayes"]
ax.bar(["Frozen figure", "District growth", "Own trend only", "Hierarchical Bayes"],
       [h1[f"{n}_ape_mean"] for n in names], color=["#bbb", "#bbb", "#bbb", "#2a6f97"])
ax.set_ylabel("mean absolute % error, 1 year ahead")
ax.set_title("Back-test 2016-2025, 81 small areas")
fig.tight_layout(); fig.savefig(f"{OUT}/fig2_backtest.png", dpi=150)

fig, ax = plt.subplots(figsize=(7, 4))
x = range(len(monthly))
ax.plot(x, monthly.district_median, color="#2a6f97")
ax.fill_between(x, monthly.district_lo90, monthly.district_hi90, color="#2a6f97", alpha=0.2)
ax.set_xticks(list(x)[::3]); ax.set_xticklabels(monthly.month[::3], rotation=45)
ax.set_title("Monthly nowcast, Test Valley (90% interval)")
ax.set_ylabel("people")
fig.tight_layout(); fig.savefig(f"{OUT}/fig3_monthly_nowcast.png", dpi=150)

print(json.dumps(summary, indent=2, default=float))
