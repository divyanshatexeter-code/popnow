"""popnow UK: back-test and monthly nowcast for every small area in the four nations.

    python scripts/run_uk.py                  # nowcast to the current month
    python scripts/run_uk.py --month 2026-12

Writes to outputs/uk/. Rules and results: docs/uk_model.md.
"""
import argparse
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from src import uk_model as uk  # noqa: E402
from src import uk_signals as us  # noqa: E402

DATA = "data/uk/uk_small_area_population.csv.gz"
OUT = "outputs/uk"
ORIGINS = range(2016, 2025)
HORIZONS = (1, 2, 3)


def load():
    d = pd.read_csv(DATA)
    P = d.set_index("code").filter(like="mye").rename(columns=lambda c: int(c[3:]))
    info = d.set_index("code")[["nation", "district", "name"]]
    return P.astype(float), info


def _one(job):
    P, info = load()
    return uk.backtest(P, info, [job[0]], [job[1]], us.standard_signals(P, info)[0])


def nation_errors(r):
    """Nation totals: forecast against outcome at every origin and horizon."""
    t = r.groupby(["nation", "horizon", "origin"])[["pred", "actual", "frozen"]].sum().reset_index()
    t["err_pct"] = (t.pred / t.actual - 1) * 100
    t["err_frozen_pct"] = (t.frozen / t.actual - 1) * 100
    return t


def checks(a, d):
    rows = []
    for n in a.nation.unique():
        x = a[a.nation == n].set_index("horizon")
        y = d[d.nation == n].set_index("horizon")
        for rule, h in (("U1", 1), ("U2", 2)):
            if h in x.index:
                best = min(x.mape_frozen[h], x.mape_own_trend[h])
                rows.append((rule, n, h, x.mape_pred[h], f"< {best:.3f}", x.mape_pred[h] < best))
        for h in (1, 2):
            if h in x.index:
                rows.append(("U3", n, h, x.coverage90[h], "85 to 97", 85 <= x.coverage90[h] <= 97))
        rows.append(("U4", n, 1, x.bias[1], "-0.5 to 0.5", abs(x.bias[1]) <= 0.5))
        rows.append(("U5", n, 1, y.coverage90[1], "85 to 97", 85 <= y.coverage90[1] <= 97))
    out = pd.DataFrame(rows, columns=["rule", "nation", "horizon", "value", "must", "ok"])
    return out.assign(result=np.where(out.ok, "PASS", "FAIL")).drop(columns="ok")


def main(month):
    os.makedirs(OUT, exist_ok=True)
    P, info = load()
    jobs = [(o, h) for o in ORIGINS for h in HORIZONS if o + h <= P.columns.max()]
    with ProcessPoolExecutor(min(4, os.cpu_count() or 1)) as ex:
        parts = list(ex.map(_one, jobs))
    r = pd.concat([p[0] for p in parts])
    d = pd.concat([p[1] for p in parts])
    a_sc, d_sc = uk.score(r), uk.score(d)
    a_sc.round(3).to_csv(f"{OUT}/backtest_areas.csv", index=False)
    d_sc.round(3).to_csv(f"{OUT}/backtest_districts.csv", index=False)
    uk.score(r, ("nation", "horizon", "origin")).round(3).to_csv(f"{OUT}/backtest_by_origin.csv", index=False)
    nat = nation_errors(r)
    nat.round(3).to_csv(f"{OUT}/backtest_nations.csv", index=False)
    d.reset_index(names="district").round(3).to_csv(f"{OUT}/backtest_district_detail.csv.gz", index=False)
    chk = checks(a_sc, d_sc)

    signals, k = us.standard_signals(P, info)
    A, D = uk.nowcast(P, info[["nation", "district"]], month, signals)
    assert A[["pred", "lo90", "hi90"]].notna().all().all() and D[["pred", "lo90", "hi90"]].notna().all().all()
    exact = np.isclose(A.groupby("district").pred.sum().reindex(D.index), D.pred, rtol=1e-9).all()
    chk.loc[len(chk)] = ["U6", "UK", 0, float(exact), "exact", "PASS" if exact else "FAIL"]
    chk.round(3).to_csv(f"{OUT}/checks.csv", index=False)
    A = A.join(info[["name"]])
    cols = ["name", "district", "nation", "anchor_year", "anchor_pop", "month", "pred", "lo90", "hi90"]
    A[cols].round({"pred": 0, "lo90": 0, "hi90": 0}).to_csv(f"{OUT}/nowcast_areas_{month}.csv.gz")
    D.round(0).rename_axis("district").to_csv(f"{OUT}/nowcast_districts_{month}.csv")
    N = A.groupby("nation").agg(areas=("pred", "size"), anchor_year=("anchor_year", "first"),
                                anchor_pop=("anchor_pop", "sum"), pred=("pred", "sum"))
    N.round(0).to_csv(f"{OUT}/nowcast_nations_{month}.csv")
    json.dump(dict(month=month, gp_cleaning_k=round(k, 4), areas=int(len(A)), missing=int(A.pred.isna().sum()),
                   districts=int(len(D)), uk_total=float(round(A.pred.sum())),
                   checks_passed=int((chk.result == "PASS").sum()), checks=int(len(chk))),
              open(f"{OUT}/summary.json", "w"), indent=1)
    for t in (a_sc.round(2), d_sc.round(2), chk.round(2), N.round(0)):
        print(t.to_string(), "\n")
    print(open(f"{OUT}/summary.json").read())


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--month", default=str(pd.Period.now("M")))
    main(p.parse_args().month)
