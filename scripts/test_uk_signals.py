"""Do new homes and GP registrations improve the UK model on unseen years?

Same origins, areas and target years for every version. Rule: docs/uk_model.md.
Writes outputs/uk/signal_test.csv (by year) and outputs/uk/signal_decision.csv.
"""
import os
import sys
from concurrent.futures import ProcessPoolExecutor

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import pandas as pd  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scripts.run_uk import OUT, load  # noqa: E402
from src import uk_model as uk  # noqa: E402
from src import uk_signals as us  # noqa: E402

JOBS = [(n, o, h) for n in ("England", "Wales") for h in (1, 2, 3) for o in range(2016, 2026 - h)]


def one(job):
    nation, o, h = job
    P, info = load()
    keep = info.index[info.nation == nation]
    P, info = P.loc[keep], info.loc[keep, ["nation", "district"]]
    homes = us.homes_signal(P)
    versions = {"growth": [], "homes": [[homes]]}
    if nation == "England":
        gp = us.gp_signal(P, info)
        versions |= {"homes+gp": [[homes, gp]], "gp": [[gp]]}
    fast = (P[2021] / P[2011] - 1) > 0.10
    rows = []
    for v, sets in versions.items():
        r, d = uk.backtest(P, info, [o], [h], {nation: sets})
        e = (r.pred / r.actual - 1).abs() * 100
        de = (d.pred / d.actual - 1) * 100
        rows.append(dict(nation=nation, origin=o, horizon=h, version=v, mape=e.mean(),
                         mape_fast=e[fast.reindex(e.index)].mean(), p90=e.quantile(.9),
                         bias=((r.pred / r.actual - 1) * 100).mean(),
                         coverage=r.actual.between(r.lo90, r.hi90).mean() * 100,
                         width=((r.hi90 - r.lo90) / r.actual).median() * 100,
                         district_mape=de.abs().mean(), total_err=(r.pred.sum() / r.actual.sum() - 1) * 100,
                         district_coverage=d.actual.between(d.lo90, d.hi90).mean() * 100,
                         mape_frozen=((r.frozen / r.actual - 1).abs() * 100).mean()))
    return rows


def decide(t, nation, new, old, usable):
    ok, out = True, []
    for h in (1, 2):
        x = t[(t.nation == nation) & (t.horizon == h) & t.origin.isin(usable(h))].pivot(
            index="origin", columns="version", values="mape")
        wins = int((x[new] < x[old]).sum())
        good = x[new].mean() < x[old].mean() and wins * 2 > len(x)
        ok &= good
        out.append(dict(nation=nation, new=new, against=old, horizon=h, years=len(x), wins=wins,
                        mape_new=x[new].mean(), mape_old=x[old].mean()))
    for r in out:
        r["decision"] = "KEEP" if ok else "DROP"
    return out


if __name__ == "__main__":
    with ProcessPoolExecutor(int(os.environ.get("WORKERS", 4))) as ex:
        t = pd.DataFrame([r for x in ex.map(one, JOBS) for r in x])
    t.round(4).to_csv(f"{OUT}/signal_test.csv", index=False)
    # GP counts start in 2016, so two finished past outcomes exist only from origin 2017 + h
    dec, early = [], lambda h: range(2016, 2026)
    for n in ("England", "Wales"):
        dec += decide(t, n, "homes", "growth", early)
    base = "homes" if dec[0]["decision"] == "KEEP" else "growth"
    dec += decide(t, "England", "homes+gp" if base == "homes" else "gp", base, lambda h: range(2017 + h, 2026))
    dec = pd.DataFrame(dec).round(4)
    dec.to_csv(f"{OUT}/signal_decision.csv", index=False)
    print(dec.to_string())
    print(t[t.origin >= 2017 + t.horizon].groupby(["nation", "horizon", "version"]).mean().round(2).to_string())
