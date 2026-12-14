"""Layer D (flows): new homes by LSOA and month, from public data only.

Two public sources, each used for what it does best:

  EPC new-dwelling certificates (MHCLG register, de-duplicated by home)
      -> WHEN homes are completed, month by month, by LSOA.
         Known problem: from 2022 the bulk export holds only part of the
         new-build certificates (docs/source_register.md, section 3).
  VOA council tax stock by build year (CTSOP 4.1, 31 March 2026 release)
      -> HOW MANY homes were built in each calendar year, by LSOA.
         Published about 6 months after its 31 March reference date, so the
         latest build years are not known in real time.

Primary series ("voa_level"): for every build year that VOA had published by the
decision date, each LSOA's VOA count is spread across the months of that year in
the same pattern as its EPC lodgements. For later years, EPC counts are scaled
by the district VOA/EPC ratio of the last two published years.

Sensitivity series ("raw_epc"): EPC counts as they are, no scaling.

Fallback series ("voa_only", for districts without an EPC extract yet): VOA counts
spread evenly over the months of their build year; years VOA has not published
are filled with the average of the two latest published years.

Everything here is built "as at" a decision date, so a back-test never reads a
VOA year or an EPC lodgement that was not available on that date.
"""
from dataclasses import dataclass

import numpy as np
import pandas as pd

EPC_PATH = "data/samples/epc_newbuild_lsoa_month_testvalley.csv"
VOA_PATH = "data/raw/voa_ctsop4_1_build_year_testvalley_2026-03-31.csv"
DISTRICT = "E07000093"
FIRST_MONTH = pd.Period("2008-01", "M")
SUPPRESSED_VALUE = 2.5  # VOA shows counts of 1-4 as [c]; use the midpoint
VOA_PUBLISH_MONTH = 10  # release for 31 March of year R is out by October of year R
                        # (the 2026 release was published 24 Sep 2026)


@dataclass
class NewHomes:
    """Monthly new homes (n x M) and the matching month index."""
    codes: pd.Index
    months: pd.PeriodIndex
    values: np.ndarray          # new homes per LSOA per month
    epc_last_month: pd.Period   # last month with EPC data at the decision date
    voa_last_year: int          # last complete VOA build year at the decision date
    scale_recent: float         # ratio used for months after voa_last_year

    def cumulative(self):
        """C[:, k] = new homes up to and including month k. C[:, 0] is 0 padding."""
        return np.concatenate([np.zeros((len(self.codes), 1)), self.values.cumsum(1)], 1)

    def month_index(self, period):
        """Position of a month in `cumulative()` (1-based because of the padding)."""
        return (pd.Period(period, "M") - self.months[0]).n + 1

    def window_sum(self, start, end, delay=0.0):
        """New homes in months (start, end], shifted back by `delay` months."""
        C = self.cumulative()
        return _interp(C, self.month_index(end) - delay) - _interp(C, self.month_index(start) - delay)


def _interp(C, x):
    k0 = int(np.floor(x))
    f = x - k0
    k0 = min(max(k0, 0), C.shape[1] - 1)
    k1 = min(k0 + 1, C.shape[1] - 1)
    return C[:, k0] * (1 - f) + C[:, k1] * f


def load_epc(codes, path=EPC_PATH):
    e = pd.read_csv(path)
    e["month"] = pd.PeriodIndex(e.month, freq="M")
    E = e.pivot_table(index="lsoa21cd", columns="month", values="new_dwelling_epcs",
                      aggfunc="sum", fill_value=0)
    months = pd.period_range(FIRST_MONTH, E.columns.max(), freq="M")
    return E.reindex(index=codes, columns=months, fill_value=0).fillna(0).astype(float)


def load_voa(path=VOA_PATH, district=DISTRICT):
    v = pd.read_csv(path, na_values="c").set_index("ecode")
    years = [int(c[3:]) for c in v.columns if c.startswith("bp_")]
    out = v[[f"bp_{y}" for y in years]].set_axis(years, axis=1)
    lsoa = out.drop(district).fillna(SUPPRESSED_VALUE)
    return lsoa, out.loc[district], v.drop(district).all_properties


def voa_last_complete_year(decision_date):
    """Latest calendar build year VOA had published by the decision date."""
    d = pd.Period(decision_date, "M")
    release_year = d.year if d.month >= VOA_PUBLISH_MONTH else d.year - 1
    return release_year - 1


def build(codes, decision_date, mode="voa_level", epc_path=EPC_PATH, voa_path=VOA_PATH,
          fill_to=None, district=DISTRICT):
    """New homes per LSOA per month as known at `decision_date`.

    fill_to: extend the series to this month. Months after the last EPC month are
    filled with each LSOA's average of its last 12 known months (flagged provisional
    by the caller).
    """
    dd = pd.Period(decision_date, "M")
    if mode == "voa_only":
        return _build_voa_only(codes, dd, voa_path, district, fill_to)
    E = load_epc(codes, epc_path)
    E = E.loc[:, :dd]  # no lodgement after the decision date
    epc_last = E.columns.max()
    voa_lsoa, voa_dist, _ = load_voa(voa_path, district)
    last_voa = voa_last_complete_year(dd)
    years_known = [y for y in voa_lsoa.columns if y <= last_voa and y < 2026]

    M = E.copy()
    ref = [y for y in years_known if y >= last_voa - 1]
    epc_year = E.T.groupby(E.columns.year).sum().T  # LSOA x calendar year
    scale = float(voa_dist[ref].sum() / epc_year[ref].sum().sum()) if ref else 1.0
    if mode == "voa_level":
        for y in sorted(set(E.columns.year)):
            cols = [m for m in E.columns if m.year == y]
            if y in years_known:
                tot = epc_year[y]
                share = E[cols].div(tot.where(tot > 0), axis=0)
                share = share.fillna(1.0 / 12)  # no EPC that year: spread evenly
                M[cols] = share.mul(voa_lsoa[y].reindex(codes).fillna(0), axis=0)
            elif y > max(years_known, default=0):
                M[cols] = E[cols] * scale
            # years before VOA's first single build year (2009) keep raw EPC counts
    elif mode != "raw_epc":
        raise ValueError(mode)
    else:
        scale = 1.0

    if fill_to is not None and pd.Period(fill_to, "M") > epc_last:
        extra = pd.period_range(epc_last + 1, fill_to, freq="M")
        avg = M.iloc[:, -12:].mean(1)
        M = pd.concat([M, pd.DataFrame({m: avg for m in extra})], axis=1)
    return NewHomes(codes=pd.Index(codes), months=pd.PeriodIndex(M.columns), values=M.values,
                    epc_last_month=epc_last, voa_last_year=last_voa, scale_recent=scale)


def _build_voa_only(codes, dd, voa_path, district, fill_to):
    voa_lsoa, _, _ = load_voa(voa_path, district)
    last_voa = voa_last_complete_year(dd)
    end = max(dd, pd.Period(fill_to, "M")) if fill_to is not None else dd
    months = pd.period_range(FIRST_MONTH, end, freq="M")
    known = [y for y in voa_lsoa.columns if y <= last_voa and y < 2026]
    V = voa_lsoa.reindex(codes).fillna(0)
    recent = V[[y for y in known if y >= last_voa - 1]].mean(axis=1)
    first = min(voa_lsoa.columns)
    cols = {}
    for m in months:
        if m.year in known:
            cols[m] = V[m.year] / 12
        elif m.year < first:
            cols[m] = V[first] / 12  # before VOA's first single build year
        else:
            cols[m] = recent / 12
    M = pd.DataFrame(cols, index=codes)
    return NewHomes(codes=pd.Index(codes), months=pd.PeriodIndex(M.columns), values=M.values,
                    epc_last_month=dd, voa_last_year=last_voa, scale_recent=1.0)
