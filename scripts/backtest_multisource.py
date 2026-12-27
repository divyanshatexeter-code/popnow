"""Rolling back-test of the multi-source model. See docs/multi_source_rules.md.

    python scripts/backtest_multisource.py     # under a minute on 4 cores
"""
import os
import sys
from multiprocessing import Pool

os.environ.setdefault("OMP_NUM_THREADS", "1")
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import numpy as np
import pandas as pd

from src import multi_source as ms

OUT = os.path.join(os.path.dirname(__file__), "..", "outputs", "multi")
SETS = {"final": ("gp", "payroll"), "final without GP": ("payroll",), "final without payroll": ("gp",),
        "final plus new homes": ("gp", "payroll", "homes"), "official, births, deaths, migration only": ()}
D = ms.load()


def one(job):
    target, h, name = job
    anchor = target - h
    m = ms.prepare(D, anchor, target, SETS[name])
    z = ms.fit_mode(m)
    s, v, _ = ms.smooth(z, m)
    pop, sd = ms.combine(m, s, v, ms.national_path(D, anchor, target))
    j = ms.month(target, 6)
    r = pd.DataFrame({"la": m["las"], "nation": m["nation"], "target": target, "horizon": h, "model": name,
                      "estimate": pop[:, j], "lo90": pop[:, j] * np.exp(-1.645 * sd[:, j]),
                      "hi90": pop[:, j] * np.exp(1.645 * sd[:, j]), "official": D["official"][f"population_{target}"]})
    rows = [r]
    if name == "final":
        for k, x in ms.simple(D, anchor, target).items():
            rows.append(r.assign(model=k, estimate=x, lo90=np.nan, hi90=np.nan))
    return pd.concat(rows), {"target": target, "horizon": h, "model": name, **dict(zip(ms.PARAMS, ms.natural(ms.full(z, m))))}


def scores(d, by):
    d = d.assign(err=100 * (d.estimate / d.official - 1))
    d["abs"] = d.err.abs()
    d["inside"] = np.where(d.lo90.isna(), np.nan, (d.official >= d.lo90) & (d.official <= d.hi90))
    d["width"] = 100 * (d.hi90 - d.lo90) / d.estimate
    return d.groupby(by).agg(error=("abs", "mean"), bias=("err", "mean"), worst=("abs", "max"),
                             coverage=("inside", "mean"), width=("width", "mean")).reset_index()


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    jobs = [(t, h, n) for t in range(2018, 2026) for h in (1, 2) for n in SETS]
    with Pool(4) as p:
        res = p.map(one, jobs, 1)
    d = pd.concat([r for r, _ in res])
    d.round(1).to_csv(f"{OUT}/backtest_detail.csv.gz", index=False)
    pd.DataFrame([q for _, q in res]).to_csv(f"{OUT}/backtest_settings.csv", index=False)
    uk = scores(d, ["horizon", "model"])
    uk.round(4).to_csv(f"{OUT}/backtest_scores.csv", index=False)
    scores(d, ["horizon", "model", "nation"]).round(4).to_csv(f"{OUT}/backtest_by_nation.csv", index=False)
    scores(d, ["horizon", "model", "target"]).round(4).to_csv(f"{OUT}/backtest_by_year.csv", index=False)
    print(uk.round(3).to_string())
