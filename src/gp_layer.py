"""GP registration layer: a timely growth signal from NHS GP registrations by LSOA.

The GP files give registered patients by practice and LSOA, quarterly (January, April,
July, October). We sum over practices to get patients living in each LSOA.

What this layer does
--------------------
GP lists over-count residents (people who moved away stay registered until lists are
cleaned) and the over-count differs by LSOA (it is large near universities). So the
*level* is biased, but the *growth* between two releases carries timely information
about new residents. The layer turns GP growth into an estimate:

    gp_ratio estimate for year T = household residents at origin o
                                    x GP(April T) / GP(April o)

April is the latest LSOA release before the decision date (30 June), so the back-test
uses no data that would not have existed at the time.

The layer is then combined with v1 by a weight chosen only from earlier origins
(`combine`), so the back-test stays honest.

LSOA boundaries
---------------
NHS files used 2011 LSOAs until April 2024 and 2021 LSOAs from July 2024. In the two
pilot districts only Test Valley has 2011 LSOAs that were split in 2021. For those the
child LSOAs take their parent's growth whenever a child count is missing at either end.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

# 2011 LSOA -> 2021 LSOAs it was split into. Checked by matching totals between
# the July 2024 files published on both boundaries (parent count = sum of children).
SPLITS = {
    "E01023199": ["E01035450", "E01035451", "E01035452"],
    "E01023155": ["E01035453", "E01035454", "E01035455", "E01035456", "E01035457"],
    "E01023201": ["E01035458", "E01035459", "E01035460", "E01035461", "E01035462"],
}
PARENT = {c: p for p, cs in SPLITS.items() for c in cs}


def load_gp(path="data/raw/gp_lsoa_apr_jul_2016_2026.csv", month=4):
    """Patients by LSOA code (as published) x year, for releases in `month`."""
    d = pd.read_csv(path, parse_dates=["extract_date"])
    d = d[d.extract_date.dt.month == month]
    g = d.pivot_table(index="lsoa_code", columns=d.extract_date.dt.year,
                      values="gp_registered_all_persons", aggfunc="sum")
    # Parent totals for every year: published value, or the sum of its children.
    for p, cs in SPLITS.items():
        kids = g.reindex(cs)
        summed = kids.sum(min_count=len(cs))
        if p not in g.index:
            g.loc[p] = np.nan
        g.loc[p] = g.loc[p].fillna(summed)
    return g.sort_index()


def gp_ratio(gp: pd.DataFrame, code: str, o: int, t: int) -> float:
    """Growth ratio GP(t)/GP(o) for a 2021 LSOA, falling back to its 2011 parent."""
    def val(c, y):
        return gp.at[c, y] if (c in gp.index and y in gp.columns) else np.nan
    a, b = val(code, o), val(code, t)
    if (np.isnan(a) or np.isnan(b)) and code in PARENT:
        a, b = val(PARENT[code], o), val(PARENT[code], t)
    if np.isnan(a) or np.isnan(b) or a <= 0:
        return np.nan
    return b / a


def ratio_estimates(H: pd.DataFrame, gp: pd.DataFrame, origins, horizons):
    """GP-ratio estimate for each LSOA, origin and horizon (targets with truth only)."""
    rows = []
    for o in origins:
        for h in horizons:
            t = o + h
            for code in H.index:
                r = gp_ratio(gp, code, o, t)
                rows.append((code, o, h, H.at[code, o] * r))
    return pd.DataFrame(rows, columns=["code", "origin", "horizon", "gp_ratio"])


def combine(detail: pd.DataFrame, base="v1", signal="gp_ratio",
            group_col="group", grid=np.linspace(0, 1, 21), min_past=1):
    """Blend base and signal: w*signal + (1-w)*base, w chosen per group and horizon
    from origins whose target year is at or before the current origin (so the weight
    uses only results known at the decision date). Before enough history, w = 0."""
    out = detail.copy()
    out["w_gp"] = 0.0
    for (g, h), sub in out.groupby([group_col, "horizon"]):
        for o in sorted(sub.origin.unique()):
            past = sub[(sub.origin + sub.horizon) <= o]
            if past.origin.nunique() < min_past or past[signal].isna().all():
                continue
            ape = [np.nanmean(np.abs(w * past[signal] + (1 - w) * past[base]
                                     - past.actual) / past.actual) for w in grid]
            out.loc[sub.index[sub.origin == o], "w_gp"] = grid[int(np.nanargmin(ape))]
    w = out.w_gp
    sig = out[signal].fillna(out[base])
    out[f"{base}_gp"] = w * sig + (1 - w) * out[base]
    # Interval: shift the base interval by the change in the central estimate.
    for side in ("lo90", "hi90"):
        if f"{base}_{side}" in out:
            out[f"{base}_gp_{side}"] = out[f"{base}_{side}"] + (out[f"{base}_gp"] - out[base])
    return out
