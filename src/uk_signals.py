"""Extra evidence for the UK model: new homes (England, Wales) and GP registrations (England).

Each signal is a function (o, h, lag) -> features for a forecast from 30 June o to 30 June
o+h, using only releases out by 30 June of the information year I = o + h - lag:
  new homes  VOA council tax build years up to I - 2 (see src/new_homes.py)
  GP lists   the April release of year I
lag = 1 is used for months before the target date, so nothing later than the month is read.
"""
import numpy as np
import pandas as pd

FIRST_BUILD_YEAR = 2009
FIRST_GP_YEAR = 2016


def homes_signal(P, path="data/uk/voa_new_homes_lsoa_2026.csv.gz"):
    V = pd.read_csv(path, index_col=0)
    V = V[[c for c in V if c.startswith("bp_")]].rename(columns=lambda c: int(c[3:])).reindex(P.index)

    def f(o, h, lag):
        info = o + h - lag
        y = [max(info - k, FIRST_BUILD_YEAR) for k in (2, 3, 4, 5)]
        base = P[o].clip(lower=1)
        return pd.DataFrame({"homes_a": V[y[0]] / base, "homes_b": V[y[1]] / base,
                             "homes_c": (V[y[2]] + V[y[3]]) / 2 / base})
    return f


def _groups(codes, changes):
    """Smallest groups of areas that cover the same ground in 2011 and 2021 codes."""
    parent = {}

    def find(x):
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    # tag the year: a code can appear in both sets with different boundaries
    for a, b in zip(changes.lsoa11, changes.lsoa21):
        parent[find(("11", a))] = find(("21", b))
    ch11, ch21 = set(changes.lsoa11), set(changes.lsoa21)
    g = lambda year, c: str(find((year, c))) if c in (ch11 if year == "11" else ch21) else c
    return (lambda s, year: s.groupby([g(year, c) for c in s.index]).sum(min_count=1),
            pd.Series({c: g("21", c) for c in codes}))


def load_gp(P, info, path="data/uk/gp_april_lsoa.csv.gz", changes="data/uk/lsoa_2011_2021_changes.csv"):
    """GP counts: on 2021 areas (from 2025), and on common ground for all years."""
    G = pd.read_csv(path, index_col=0).astype(float)
    eng = info.index[info.nation == "England"]
    agg, group = _groups(eng, pd.read_csv(changes))
    common = {}
    for y in range(FIRST_GP_YEAR, 2027):
        s = G[f"gp{y}"].dropna()
        common[y] = agg(s, "11" if y <= 2024 else "21")
    own = pd.DataFrame({y: G[f"gp{y}"].reindex(eng) for y in (2025, 2026)})
    return own, pd.DataFrame(common), group


def cleaning_step(P, common, group, placebo=(2023, 2024, 2025)):
    """Size of the 2026 GP list clean-up: share k of each area's over-count removed.

    Same idea as src/gp_layer.py: how much further GP counts fell in 2026 than their own
    recent trend, per point of over-count in the year before, less the same slope in
    ordinary years.
    """
    M = P.loc[group.index].groupby(group).sum()

    def slope(y):
        g = np.log(common.reindex(M.index)).diff(axis=1)
        dev = g[y] - g[[y - 1, y - 2, y - 3]].mean(axis=1)
        x = 1 - M[y - 1] / common[y - 1].reindex(M.index)
        ok = np.isfinite(dev) & np.isfinite(x) & x.between(-0.5, 0.5)
        return np.polyfit(x[ok], dev[ok], 1)[0]

    k = max(0.0, -(slope(2026) - np.mean([slope(y) for y in placebo])))
    excess = (1 - M[2025] / common[2025].reindex(M.index)).clip(0, 0.5)
    return k, excess


def undo_cleaning(P, gp):
    own, common, group = gp
    k, excess = cleaning_step(P, common, group)
    own, common = own.copy(), common.copy()
    common[2026] /= 1 - k * excess.reindex(common.index).fillna(0)
    own[2026] /= 1 - k * excess.reindex(group).set_axis(group.index)
    return (own, common, group), k


def standard_signals(P, info):
    """The versions kept after scripts/test_uk_signals.py, best first, and the clean-up size."""
    homes = homes_signal(P)
    gp, k = load_gp(P, info), None
    if 2025 in P.columns:
        gp, k = undo_cleaning(P, gp)
    return {"England": [[homes, gp_signal(P, info, gp)], [homes]], "Wales": [[homes]]}, k


def gp_signal(P, info, gp=None):
    own, common, group = gp or load_gp(P, info)
    dist = info.district.reindex(group.index)

    def f(o, h, lag):
        i = o + h - lag
        out = pd.DataFrame(np.nan, index=P.index, columns=["gp", "gp_d"])
        if o < FIRST_GP_YEAR or i > 2026:
            return out
        if o >= 2025:
            a, b = own[o], own[i]
        else:  # split areas take the growth of the area they were split from
            a, b = common[o].reindex(group).set_axis(group.index), common[i].reindex(group).set_axis(group.index)
        g = np.log(b / a)
        w = P[o].reindex(group.index)
        d = np.log((w * np.exp(g)).groupby(dist).transform("sum") / w.groupby(dist).transform("sum"))
        out.loc[group.index, "gp"], out.loc[group.index, "gp_d"] = g, d
        return out
    return f
