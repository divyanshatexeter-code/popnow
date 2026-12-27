"""Month-by-month re-run of the UK model since Census 2021, matched to official figures.

    python scripts/hindcast_uk.py [FOLDER_FOR_LARGE_AREA_FILE]

Two tracks, each using only official figures dated at or before its starting year:
  recent     starts from the latest 30 June before the month (1 to 12 months ahead)
  published  starts from the latest figure that would have been out by that month, assuming
             today's delays: 18 months (27 in Scotland). This is what a real user would see.

In England and Wales it also reads new homes, and in England GP registrations, using only
releases out by the 30 June on or before the month.

Official figures are today's revised series, not first releases, so real errors would have
been larger. They exist for 30 June only, plus the census on 21 March 2021 (England and
Wales). Every other month is an estimate that nothing official can check.
Writes to outputs/hindcast/. Results: docs/hindcast.md.
"""
import os
import sys
from concurrent.futures import ProcessPoolExecutor

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scripts.run_uk import load  # noqa: E402
from src import uk_model as uk  # noqa: E402
from src import uk_signals as us  # noqa: E402

OUT = "outputs/hindcast"
FIRST, LAST = pd.Period("2021-03", "M"), pd.Period("2026-12", "M")
DELAY = {"England": 18, "Wales": 18, "Northern Ireland": 18, "Scotland": 27}
ANCHORS, MAX_H = range(2018, 2026), 4
COLS = ["pred", "lo90", "hi90"]


def anchor_for(month, nation, track, last_year):
    """Latest mid-year a track may start from in `month`."""
    wait = 1 if track == "recent" else DELAY[nation]
    m = pd.Period(month, "M") - wait
    return min(m.year if m.month >= 6 else m.year - 1, last_year)


def _fit(job):
    o, h, lag = job
    P, info = load()
    signals, _ = us.standard_signals(P, info)
    P = P[[y for y in P.columns if y <= o]]  # nothing later than the starting year is passed on
    a, d = uk.forecast(P, info, o, h, signals, lag)
    return job, a, d


def mix(a, b, w):
    f = lambda x: np.log(x[COLS].clip(lower=1e-9))
    return np.exp((1 - w) * f(a) + w * f(b))


def score(x, keys):
    out = []
    for k, g in x.groupby(keys):
        g = g[g.actual > 0]
        e, f = g.pred / g.actual - 1, g.frozen / g.actual - 1
        out.append(dict(zip(keys, k), n=len(g), months_ahead=int(g.months_ahead.iloc[0]),
                        mape=e.abs().mean() * 100, mape_frozen=f.abs().mean() * 100, bias=e.mean() * 100,
                        total_err=(g.pred.sum() / g.actual.sum() - 1) * 100,
                        coverage90=g.actual.between(g.lo90, g.hi90).mean() * 100))
    return pd.DataFrame(out)


def main(big_dir=None):
    os.makedirs(OUT, exist_ok=True)
    P, info = load()
    census = pd.read_csv("data/uk/census_2021_ts001_lsoa.csv.gz").set_index("code").census_2021
    with ProcessPoolExecutor(4) as ex:
        fits = {j: (a, d) for j, a, d in ex.map(_fit, [(o, h, lag) for o in ANCHORS
                                                       for h in range(1, MAX_H + 1) for lag in (0, 1) if o + h - lag <= 2026])}
    matched, dmatched, monthly, wide = [], [], [], {}
    for nation, idx in info.groupby("nation").groups.items():
        dist = info.district.loc[idx]
        years = [y for y in P.columns if P.loc[idx, y].notna().any()]
        for track in ("recent", "published"):
            for m in pd.period_range(FIRST, LAST, freq="M"):
                o = anchor_for(m, nation, track, max(years))
                if o - 1 not in years:  # growth needs two published years
                    continue
                k = (m - pd.Period(f"{o}-06", "M")).n
                h, w = divmod(k, 12)
                w /= 12
                base = P.loc[idx, [o] * 3].set_axis(COLS, axis=1)
                dbase = base.groupby(dist).sum()

                def at(h, lag=0):
                    if h == 0:
                        return base, dbase
                    a, d = fits[o, h, lag]
                    return a.loc[idx], d[d.nation == nation]

                (a0, d0), (a1, d1) = at(h), at(h + 1, 1) if w else at(h)
                A, D = mix(a0, a1, w), mix(d0, d1, w)
                s = A.pred.groupby(dist).sum()
                D = D.mul(s / D.pred, axis=0)  # districts equal the sum of their areas
                truth, kind = None, "estimate only"
                if m.month == 6 and m.year in years:
                    truth, kind = P.loc[idx, m.year], "official mid-year"
                elif str(m) == "2021-03" and nation in ("England", "Wales"):
                    truth, kind = census.reindex(idx), "Census 2021"
                monthly.append(D.assign(nation=nation, track=track, month=str(m), start_year=o, months_ahead=k,
                                        official=np.nan if truth is None else truth.groupby(dist).sum(), check=kind))
                if track == "recent":
                    wide.setdefault(str(m), []).append(A.pred)
                if truth is not None:
                    tag = dict(nation=nation, track=track, month=str(m), months_ahead=k)
                    matched.append(A.assign(actual=truth, frozen=P.loc[idx, o], **tag))
                    dmatched.append(D.assign(actual=truth.groupby(dist).sum(),
                                             frozen=P.loc[idx, o].groupby(dist).sum(), **tag))
    keys = ["track", "nation", "month"]
    sa, sd = score(pd.concat(matched), keys), score(pd.concat(dmatched), keys)
    sa.round(3).to_csv(f"{OUT}/uk_match_areas.csv", index=False)
    sd.round(3).to_csv(f"{OUT}/uk_match_districts.csv", index=False)
    M = pd.concat(monthly).rename_axis("district").reset_index()
    M.round(0).to_csv(f"{OUT}/uk_monthly_districts.csv.gz", index=False)
    N = M.groupby(keys + ["start_year", "months_ahead", "check"])[["pred", "official"]].sum(min_count=1).reset_index()
    N["gap_pct"] = (N.pred / N.official - 1) * 100
    N.round(3).to_csv(f"{OUT}/uk_monthly_nations.csv", index=False)
    if big_dir:
        W = pd.DataFrame({m: pd.concat(v) for m, v in wide.items()}).round(0).astype("Int64")
        info[["name", "district", "nation"]].join(W).to_csv(f"{big_dir}/uk_monthly_areas_2021-03_to_2026-12.csv.gz")
    print(sa.round(2).to_string(), "\n\n", sd.round(2).to_string())
    print(N.query("nation in ['England', 'Scotland'] and track == 'published'").tail(3))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else None)
