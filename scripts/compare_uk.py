"""Two side checks on the UK run (needs outputs/uk/ from scripts/run_uk.py):

1. District totals for mid-2024, England and Wales: popnow made with data to mid-2022 and
   mid-2023, and ONS's admin-based estimates (ABPE), each against the official estimate.
2. Fast-growing areas (population up more than 10% from 2011 to 2021) against the rest.
"""
import os
import sys

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scripts.run_uk import OUT, load  # noqa: E402
from src import uk_model as uk  # noqa: E402
from src import uk_signals as us  # noqa: E402

P, info = load()
off = P.groupby(info.district).sum()
abpe = pd.read_csv("data/uk/abpe_mid2022_mid2024.csv")
# ABPE uses bilingual Welsh names and formal English ones ("Bristol, City of")
abpe["district"] = (abpe.district.str.split(" / ").str[0]
                    .replace({"Bristol, City of": "Bristol", "Herefordshire, County of": "Herefordshire",
                              "Kingston upon Hull, City of": "Kingston upon Hull"}))
ab = abpe[abpe.year == 2024].set_index("district")
bt = pd.read_csv(f"{OUT}/backtest_district_detail.csv.gz").set_index("district")
c = pd.DataFrame({"official": off[2024], "abpe": ab.abpe}).dropna()
missing = set(ab.index) ^ set(info[info.nation.isin(["England", "Wales"])].district)
print("districts compared:", len(c), "unmatched names:", sorted(missing))
for o, h in ((2023, 1), (2022, 2)):
    c[f"popnow_from_{o}"] = bt[(bt.origin == o) & (bt.horizon == h)].pred
    c[f"frozen_at_{o}"] = off[o]
rows = [dict(estimate=k, mean_abs_gap_pct=((c[k] - c.official).abs() / c.official).mean() * 100,
             mean_gap_pct=((c[k] - c.official) / c.official).mean() * 100,
             share_within_1pct=(((c[k] - c.official).abs() / c.official) < 0.01).mean() * 100)
        for k in c.columns if k != "official"]
t = pd.DataFrame(rows).round(2)
t.to_csv(f"{OUT}/abpe_comparison.csv", index=False)
print(t.to_string())

g = P[2021] / P[2011] - 1
group = pd.Series("other", P.index).where(~(g > 0.10), "fast_growing")
r, _ = uk.backtest(P, info[["nation", "district"]], range(2020, 2025), (1,), us.standard_signals(P, info)[0])
r = r[g.reindex(r.index).notna()]
r["group"] = group.reindex(r.index)
s = uk.score(r, ("nation", "group")).round(2)
s.to_csv(f"{OUT}/fast_growing_areas.csv", index=False)
print(s.to_string())
print(uk.score(r[r.district.isin(["Test Valley", "Brighton and Hove"])], ("district", "origin")).round(2).to_string())
