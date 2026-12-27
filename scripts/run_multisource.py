"""Fit the multi-source model by MCMC and write monthly estimates for every UK local authority.

    python scripts/run_multisource.py --month 2026-12     # about a minute on 4 cores
"""
import argparse
import json
import os
import sys
from multiprocessing import Pool

os.environ.setdefault("OMP_NUM_THREADS", "1")
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import numpy as np
import pandas as pd

from src import multi_source as ms

OUT = os.path.join(os.path.dirname(__file__), "..", "outputs", "multi")
# ONS, Provisional population estimate for the UK: mid-2026 (26 November 2026).
PROVISIONAL = {2026: (2026, 69_564_000)}


def chain(a):
    return ms.sample(*a[:2], seed=a[2])


def main(end, use):
    d = ms.load()
    year = int(end[:4])
    anchor = year - 1
    m = ms.prepare(d, anchor, year, use)
    z = ms.fit_mode(m)
    with Pool(4) as p:
        ch = np.stack(p.map(chain, [(m, z, s) for s in range(4)]))
    rhat, ess = ms.health(ch)
    nat = ms.national_path(d, anchor, year, PROVISIONAL.get(year))
    # Average over 200 posterior draws of the settings: within-draw variance plus between-draw variance.
    flat = ch.reshape(-1, ch.shape[2])
    pick = flat[np.linspace(0, len(flat) - 1, 200).astype(int)]
    lp, lv = [], []
    for q in pick:
        s, v, _ = ms.smooth(q, m)
        pop, sd = ms.combine(m, s, v, nat)
        lp.append(np.log(pop))
        lv.append(sd ** 2)
    lp = np.array(lp)
    pop, sd = np.exp(lp.mean(0)), np.sqrt(np.mean(lv, 0) + lp.var(0))
    pop *= nat[0] / pop.sum(0)
    o = d["official"]
    T = m["T"]
    t0 = ms.month(2015, 1)
    rows = pd.DataFrame({
        "code": np.repeat(o.la.values, T + 1 - t0), "name": np.repeat(o.name.values, T + 1 - t0),
        "nation": np.repeat(o.nation.values, T + 1 - t0),
        "month": np.tile([ms.label(t) for t in range(t0, T + 1)], len(o)),
        "population": pop[:, t0:].ravel(), "low90": (pop * np.exp(-1.645 * sd))[:, t0:].ravel(),
        "high90": (pop * np.exp(1.645 * sd))[:, t0:].ravel()})
    rows["status"] = np.where(rows.month <= f"{anchor}-06", "anchored to official estimate", "provisional")
    for c in ("population", "low90", "high90"):
        rows[c] = rows[c].round().astype(int)
    os.makedirs(OUT, exist_ok=True)
    rows.to_csv(f"{OUT}/monthly_districts.csv.gz", index=False)
    last = rows[rows.month == end].drop(columns="month").copy()
    base = o[f"population_{anchor}"].values
    last[f"official_mid_{anchor}"] = base
    last["change_since_pct"] = (100 * (last.population.values / base - 1)).round(2)
    last.to_csv(f"{OUT}/districts_{end}.csv", index=False)
    rows.groupby(["month", "nation"]).population.sum().unstack().assign(UK=lambda x: x.sum(axis=1)).to_csv(
        f"{OUT}/monthly_nations.csv")
    f = ms.free_settings(m)
    q = np.array([ms.natural(ms.full(x, m)) for x in flat])[:, f]
    pd.DataFrame({"setting": np.array(ms.PARAMS)[f], "median": np.median(q, 0), "low90": np.quantile(q, 0.05, 0),
                  "high90": np.quantile(q, 0.95, 0), "rhat": rhat, "ess": ess}).to_csv(
        f"{OUT}/settings.csv", index=False)
    j = json.dumps({"month": end, "sources": list(use), "uk": int(round(nat[0][T])),
                    "uk_low90": int(nat[0][T] - 1.645 * nat[1][T]), "uk_high90": int(nat[0][T] + 1.645 * nat[1][T]),
                    "max_rhat": round(float(rhat.max()), 4), "min_ess": int(ess.min())}, indent=1)
    open(f"{OUT}/summary.json", "w").write(j)
    print(j)


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--month", default="2026-12")
    # New homes are off: at council level they did not lower the error (rule M6).
    a.add_argument("--without", nargs="*", default=["homes"], choices=ms.SOURCES)
    a = a.parse_args()
    main(a.month, tuple(s for s in ms.SOURCES if s not in a.without))
