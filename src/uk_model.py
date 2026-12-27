"""popnow UK: one fast model for every small area in the UK.

The district model (src/v1_model.py) takes about an hour per district, so it cannot be
run for more than 300 districts. This model uses only what every nation publishes, a yearly
population count per small area, and fits in seconds:

    log(P[i,o+h] / P[i,o]) = a + b1*(last year's growth) + b2*(mean growth, last 5 years)
                               + b3*(last year's growth of the whole district) + error

Coefficients minimise absolute error (median regression), separately for each horizon h.
A nation with fewer than MIN_YEARS published years (Northern Ireland) keeps its last
published figure instead, because there the growth terms did worse than no change.
Area ranges are empirical: the spread of the model's past errors among areas that were
about as volatile. District ranges use errors from forecasts re-made at earlier origins,
split into a shock shared by all districts in a year and scatter between districts.
At origin o only years up to o are read.

Input: a long table with columns code, nation, district, year, pop.
The population is ALL usual residents (households and communal together), unlike the
district model, which estimates household residents only.
"""
import numpy as np
import pandas as pd
from scipy import stats

FEATURES = ["const", "g1", "g5", "gd"]
MIN_TRAIN_ORIGINS = 2
MIN_YEARS = 6
N_BINS = 10
LO, HI = 0.05, 0.95


def to_wide(long):
    """Population by area x year, and the nation/district of each area."""
    if long.duplicated(["code", "year"]).any():
        raise ValueError("duplicate area-year rows")
    if (long["pop"] < 0).any():
        raise ValueError("negative population")
    P = long.pivot(index="code", columns="year", values="pop").astype(float)
    info = long.drop_duplicates("code").set_index("code")[["nation", "district"]].reindex(P.index)
    return P, info


def features(P, info, o):
    """Growth features known at origin o. NaN where the area has no data at o-1."""
    L = np.log(P.clip(lower=1))
    years = [y for y in P.columns if o - 5 <= y <= o]
    g1 = L[o] - L[o - 1]
    g = L[years].diff(axis=1).iloc[:, 1:]
    tot = P[[o - 1, o]].groupby(info.district).transform("sum")
    tot = tot.where(tot > 0)
    return pd.DataFrame({"const": 1.0, "g1": g1, "g5": g.mean(axis=1),
                         "gd": np.log(tot[o] / tot[o - 1]),
                         "vol": g.abs().mean(axis=1)}, index=P.index)


def lad(X, y, iters=60, eps=1e-4):
    """Least absolute deviations by iteratively reweighted least squares."""
    w = np.ones(len(y))
    b = np.zeros(X.shape[1])
    for _ in range(iters):
        Xw = X * w[:, None]
        new = np.linalg.solve(Xw.T @ X + 1e-9 * np.eye(X.shape[1]), Xw.T @ y)
        if np.abs(new - b).max() < 1e-7:
            return new
        b = new
        w = 1 / np.maximum(np.abs(y - X @ b), eps)
    return b


def all_features(P, info, o, h, signals=(), lag=0):
    """Growth features plus any extra signals (src/uk_signals.py)."""
    return pd.concat([features(P, info, o)] + [s(o, h, lag).reindex(P.index) for s in signals], axis=1)


def names(d):
    return FEATURES + [c for c in d.columns if c not in FEATURES + ["vol", "y", "origin"]]


def training_set(P, info, o, h, signals=(), lag=0):
    """Every (area, past origin) pair whose outcome was known by origin o."""
    out = []
    for past in P.columns:
        if past - 1 not in P.columns or past + h not in P.columns or past + h > o:
            continue
        f = all_features(P, info, past, h, signals, lag)
        f["y"] = np.log(P[past + h].clip(lower=1) / P[past].clip(lower=1))
        f["origin"] = past
        out.append(f)
    if not out:
        return None
    d = pd.concat(out)
    d = d.replace([np.inf, -np.inf], np.nan).dropna()
    return None if d.empty else d


def _coefficients(d, last_figure):
    k = names(d)
    return np.zeros(len(k)) if last_figure else lad(d[k].to_numpy(), d.y.to_numpy())


def _district_log_errors(P, info, o, h, last_figure, signals=(), lag=0):
    """Log error of district totals, for forecasts re-made at every earlier origin."""
    out = []
    for past in P.columns:
        if past + h > o or past - 1 not in P.columns:
            continue
        d = None if last_figure else training_set(P, info, past, h, signals, lag)
        if not last_figure and (d is None or d.origin.nunique() < MIN_TRAIN_ORIGINS):
            continue
        f = all_features(P, info, past, h, signals, lag).dropna()
        if f.empty:  # nation not published that far back
            continue
        mu = 0 if last_figure else f[names(f)].to_numpy() @ _coefficients(d, False)
        x = pd.DataFrame({"pred": P.loc[f.index, past] * np.exp(mu), "act": P.loc[f.index, past + h]})
        t = x.groupby(info.district.loc[f.index]).sum()
        out.append(np.log(t.act / t.pred).rename(past))
    return out if len(out) > 1 else None


def district_half_width(errors):
    """90% half-width in logs, from one series of district errors per past year.

    The shared shock is measured around zero and has as many degrees of freedom as there
    are past years, so a short record gives a wider range.
    """
    shock2 = np.mean([e.mean() ** 2 for e in errors])
    scatter = np.quantile(np.abs(np.concatenate([e - e.mean() for e in errors])), HI - LO)
    return float(np.sqrt(stats.t.ppf(HI, len(errors)) ** 2 * shock2 + scatter ** 2))


def _fit_one(P, info, o, h, last_figure=False, signals=(), lag=0):
    d = training_set(P, info, o, h, signals, lag)
    if d is None or (not last_figure and d.origin.nunique() < MIN_TRAIN_ORIGINS):
        return None
    b = _coefficients(d, last_figure)
    res = d.y - d[names(d)].to_numpy() @ b
    edges = np.unique(np.quantile(d.vol, np.linspace(0, 1, N_BINS + 1)[1:-1]))
    q = res.groupby(np.digitize(d.vol, edges)).quantile([LO, HI]).unstack()
    de = _district_log_errors(P, info, o, h, last_figure, signals, lag)
    if de is None:  # too early for any re-made forecast: use in-sample errors
        base = np.concatenate([P[past].reindex(x.index).to_numpy()
                               for past, x in d.groupby("origin", sort=False)])
        t = pd.DataFrame({"pred": base * np.exp(d.y - res), "act": base * np.exp(d.y)}).groupby(
            [info.district.reindex(d.index).to_numpy(), d.origin.to_numpy()]).sum()
        de = [e for _, e in np.log(t.act / t.pred).groupby(level=1)]
    w = district_half_width(de)
    return dict(b=b, edges=edges, q=q, dq=(-w, w))


def forecast(P, info, o, h, signals=None, lag=0):
    """Central estimate and 90% range for every area at o+h, plus district ranges.

    signals: {nation: [list of signals, best first]}. The first list with enough past
    years to learn from is used; the plain growth model is the fallback.
    """
    out = pd.DataFrame(index=P.index, columns=["pred", "lo90", "hi90"], dtype=float)
    dists = []
    for nation, idx in info.groupby("nation").groups.items():
        Pn, In = P.loc[idx], info.loc[idx]
        years = [y for y in Pn.columns if y <= o and Pn[y].notna().any()]
        short = len(years) < MIN_YEARS
        m, sig = None, ()
        for sig in ([] if short else (signals or {}).get(nation, [])) + [()]:
            # signals cover every area, so the full table is passed and then cut to the nation
            cut = [lambda *a, s=s: s(*a).loc[idx] for s in sig]
            m = _fit_one(Pn, In, o, h, short, cut, lag)
            if m is not None:
                break
        if m is None:  # no past outcome in this nation yet: ranges from the other nations
            m = _fit_one(P, info, o, h, last_figure=short)
        f = all_features(Pn, In, o, h, cut if m is not None else (), lag).dropna()
        if m is None or f.empty:
            continue
        mu = f[names(f)].to_numpy() @ m["b"]
        q = m["q"].reindex(np.digitize(f.vol, m["edges"])).to_numpy()
        base = P.loc[f.index, o].to_numpy()
        out.loc[f.index, "pred"] = base * np.exp(mu)
        out.loc[f.index, "lo90"] = base * np.exp(mu + np.minimum(q[:, 0], 0))
        out.loc[f.index, "hi90"] = base * np.exp(mu + np.maximum(q[:, 1], 0))
        t = out.loc[f.index, "pred"].groupby(info.district.loc[f.index]).sum()
        dists.append(pd.DataFrame({"nation": nation, "pred": t, "lo90": t * np.exp(min(m["dq"][0], 0)),
                                   "hi90": t * np.exp(max(m["dq"][1], 0)), "last_figure": short}))
    return out, pd.concat(dists) if dists else pd.DataFrame()


def backtest(P, info, origins, horizons=(1, 2, 3), signals=None):
    rows, drows = [], []
    for o in origins:
        for h in horizons:
            if o + h not in P.columns or o - 1 not in P.columns:
                continue
            est, dist = forecast(P, info, o, h, signals)
            f = features(P, info, o)
            r = est.assign(actual=P[o + h], frozen=P[o], own_trend=P[o] * np.exp(f.g5 * h),
                           origin=o, horizon=h, nation=info.nation, district=info.district)
            r = r.dropna(subset=["pred", "actual"])
            r = r[r.actual > 0]
            rows.append(r)
            if len(dist):
                g = r.groupby("district")[["actual", "frozen"]].sum()
                drows.append(dist.join(g, how="inner").assign(origin=o, horizon=h))
    return pd.concat(rows), pd.concat(drows)


def score(r, by=("nation", "horizon")):
    out = []
    for key, x in r.groupby(list(by)):
        d = dict(zip(by, key), n=len(x))
        for m in ("pred", "frozen", "own_trend"):
            if m in x:
                d[f"mape_{m}"] = ((x[m] - x.actual).abs() / x.actual).mean() * 100
        d["bias"] = ((x.pred - x.actual) / x.actual).mean() * 100
        d["coverage90"] = x.actual.between(x.lo90, x.hi90).mean() * 100
        d["width90"] = ((x.hi90 - x.lo90) / x.actual).median() * 100
        out.append(d)
    return pd.DataFrame(out)


def nowcast(P, info, month, signals=None):
    """Estimate at the end of `month`, from each nation's own latest published year.

    Between two forecast years the log population is interpolated in a straight line. The
    later of the two uses signals one year older (lag 1), so nothing after `month` is read.
    """
    m = pd.Period(month, "M")
    areas, dists = [], []
    for nation, idx in info.groupby("nation").groups.items():
        own = P.loc[idx].dropna(axis=1, how="all")
        o = int(own.columns.max())
        t = (m - pd.Period(f"{o}-06", "M")).n / 12
        if t <= 0:
            raise ValueError(f"{month} is not after the {nation} anchor, mid-{o}")
        lo_h, w = int(np.floor(t)), t - np.floor(t)
        # pooled coefficients may use other nations, but only years up to this anchor
        P_o = P[[y for y in P.columns if y <= o]]

        def at(h, lag=0):
            if h == 0:
                a = P_o.loc[idx, [o] * 3].set_axis(["pred", "lo90", "hi90"], axis=1)
                d = a.groupby(info.district.loc[idx]).sum()
                return a, d
            a, d = forecast(P_o, info, o, h, signals, lag)
            return a.loc[idx], d[d.nation == nation][["pred", "lo90", "hi90"]]

        A0, D0 = at(lo_h)
        A1, D1 = at(lo_h + 1, 1) if w > 0 else (A0, D0)
        mix = lambda a, b: np.exp((1 - w) * np.log(a.clip(lower=1e-9)) + w * np.log(b.clip(lower=1e-9)))
        areas.append(mix(A0, A1).assign(nation=nation, district=info.district.loc[idx], anchor_year=o,
                                        anchor_pop=P.loc[idx, o], month=str(m)))
        dists.append(mix(D0, D1).assign(nation=nation, anchor_year=o, month=str(m)))
    A, D = pd.concat(areas), pd.concat(dists)
    # Districts must equal the sum of their areas; move each range with its centre.
    s = A.groupby("district").pred.sum().reindex(D.index)
    k = s / D.pred
    D[["pred", "lo90", "hi90"]] = D[["pred", "lo90", "hi90"]].mul(k, axis=0)
    return A, D
