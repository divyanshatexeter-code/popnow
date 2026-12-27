"""Build the district-by-month inputs for the multi-source model from the publishers' own files.

Usage: python scripts/build_multisource_data.py RAW_DIR SMALL_AREA_CSV VOA_CSV LSOA_CHANGES_CSV
RAW_DIR holds the downloads listed in data/multi/sources.csv. The other three files are in data/uk/ on the
UK-wide branch. Everything is put on April 2023 local authority boundaries. Outputs go to data/multi/.
"""
import glob
import os
import re
import sys
import zipfile
from multiprocessing import Pool

import numpy as np
import pandas as pd
import python_calamine as pc

OUT = os.path.join(os.path.dirname(__file__), "..", "data", "multi")
MONTHS = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"]

# Councils abolished 2019-2023 -> the April 2023 council that replaced them (whole-area mergers only),
# and two 2025 code changes back to the April 2023 code.
MERGED = {
    "E06000058": ["E06000028", "E06000029", "E07000048"],
    "E06000059": ["E07000049", "E07000050", "E07000051", "E07000052", "E07000053"],
    "E06000060": ["E07000004", "E07000005", "E07000006", "E07000007"],
    "E06000061": ["E07000150", "E07000152", "E07000153", "E07000156"],
    "E06000062": ["E07000151", "E07000154", "E07000155"],
    "E06000063": ["E07000026", "E07000028", "E07000029"],
    "E06000064": ["E07000027", "E07000030", "E07000031"],
    "E06000065": ["E07000163", "E07000164", "E07000165", "E07000166", "E07000167", "E07000168", "E07000169"],
    "E06000066": ["E07000187", "E07000188", "E07000189", "E07000190", "E07000191", "E07000246"],
    "E07000244": ["E07000205", "E07000206"],
    "E07000245": ["E07000201", "E07000204"],
    "E08000016": ["E08000038"],
    "E08000019": ["E08000039"],
}
TO_2023 = {old: new for new, olds in MERGED.items() for old in olds}

# ONS net long-term migration, year ending June, exactly as published each November (UK, people).
# Read from the "yearendingjuneYYYY" editions of ONS's provisional LTIM dataset.
LTIM = [(2022, 2021, 173000), (2022, 2022, 504000), (2023, 2022, 607000), (2023, 2023, 672000),
        (2024, 2023, 906000), (2024, 2024, 728000), (2025, 2024, 649000), (2025, 2025, 204000),
        (2026, 2025, 204000), (2026, 2026, 77000)]


def official(raw):
    rows = pc.CalamineWorkbook.from_path(f"{raw}/myeuk.xlsx").get_sheet_by_name("MYEB3").to_python()
    d = pd.DataFrame(rows[2:], columns=rows[1])
    keep = ["ladcode23", "laname23", "country"] + [
        c for c in d if re.match(r"(population|births|deaths)_\d{4}", c)]
    d = d[keep].rename(columns={"ladcode23": "la", "laname23": "name", "country": "nation"})
    num = d.columns[3:]
    d[num] = d[num].astype(float).round().astype(int)
    assert len(d) == 361
    return d


def deaths(raw):
    out = []
    for f in sorted(glob.glob(f"{raw}/deaths/*")):
        year = int(os.path.basename(f)[:4])
        wb = pc.CalamineWorkbook.from_path(f)
        for sheet in wb.sheet_names:
            rows = wb.get_sheet_by_name(sheet).to_python()
            for k, row in enumerate(rows[:20]):
                low = [c.strftime("%b").lower() if hasattr(c, "strftime") else str(c).strip().lower() for c in row]
                if "number of deaths" in low:
                    im, ic, iv = low.index("month"), low.index("code"), low.index("number of deaths")
                    for x in rows[k + 1:]:
                        if str(x[im])[:3].lower() in MONTHS and x[iv] != "":
                            out.append((year, MONTHS.index(str(x[im])[:3].lower()) + 1, x[ic], x[iv]))
                    break
                cols = {j: MONTHS.index(v[:3]) + 1 for j, v in enumerate(low) if v[:3] in MONTHS}
                if len(cols) >= 12:
                    for x in rows[k + 1:]:
                        code = [str(v).strip() for v in x[:3] if re.match(r"^[EW]\d{8}$", str(v).strip())]
                        if code:
                            out += [(year, m, code[0], x[j]) for j, m in cols.items() if x[j] != ""]
                    break
    o = pd.DataFrame(out, columns=["year", "month", "code", "deaths"])
    o["deaths"] = pd.to_numeric(o.deaths, errors="coerce")
    o = o.dropna().drop_duplicates(["year", "month", "code"])
    # Where a file lists both the new council and the ones it replaced, use the new one only.
    o["la"] = o.code.replace(TO_2023)
    both = o[o.code == o.la][["year", "month", "la"]].assign(own=1)
    o = o.merge(both, how="left", on=["year", "month", "la"])
    o = o[(o.code == o.la) | o.own.isna()]
    return o.groupby(["la", "year", "month"]).deaths.sum().astype(int).reset_index()


def payroll(raw, names):
    rows = pc.CalamineWorkbook.from_path(f"{raw}/rti.xlsx").get_sheet_by_name("19. Employees (LA)").to_python()
    i = [k for k, r in enumerate(rows) if r[0] == "Date"][0]
    code = {}
    for c, n in list(zip(rows[i - 1], rows[i]))[1:]:
        n = "North Ayrshire" if n in ("North Ayrshire mainland", "Arran and Cumbrae") else n
        code[len(code) + 1] = names[n] if str(c).startswith("S") else TO_2023.get(c, c)
    d = pd.DataFrame(rows[i + 1:]).rename(columns={0: "date"})
    d = d[d.date != ""].melt("date", var_name="j", value_name="jobs")
    d["la"] = d.j.map(code)
    d["date"] = pd.to_datetime(d.date, format="%B %Y")
    d["year"], d["month"] = d.date.dt.year, d.date.dt.month
    d = d[d.la.isin(set(names.values()))]
    return d.groupby(["la", "year", "month"]).jobs.sum().astype(int).reset_index()


def _read(path):
    f = path
    if path.endswith(".zip"):
        z = zipfile.ZipFile(path)
        n = [x for x in z.namelist() if x.lower().endswith(".csv") and "male" not in x.lower()]
        assert len(n) == 1, (path, z.namelist())
        f = z.open(n[0])
    d = pd.read_csv(f, encoding="latin1", low_memory=False)
    d.columns = [c.strip().lower().replace(" ", "_") for c in d.columns]
    return d


def _lsoa(args):
    path, look = args
    d = _read(path)
    v = "all_patients" if "all_patients" in d else "number_of_patients"
    d["la"] = d.lsoa_code.map(look)
    return os.path.basename(path)[:7], d.groupby(["practice_code", "la"])[v].sum().reset_index(name="n")


def _practice(path):
    d = _read(path)
    d = d[d.type == "GP"]
    if "age" in d:
        d = d[(d.sex.astype(str).str.upper() == "ALL") & (d.age.astype(str).str.upper() == "ALL")]
    return os.path.basename(path)[:7], d.groupby("code").number_of_patients.sum()


def gp(raw, small, changes, names):
    """Registered patients by district. Quarterly releases give home area directly. Other months scale each
    practice's latest home-area split by the change in its list. Date = month end before the 1st-of-month extract."""
    u = small[small.nation == "England"]
    look = {c: names[n] for c, n in zip(u.code, u.district)}
    for a, b in zip(changes.lsoa11, changes.lsoa21):
        if a not in look and b in look:
            look[a] = look[b]
    with Pool(4) as p:
        split = dict(p.map(_lsoa, [(f, look) for f in sorted(glob.glob(f"{raw}/gp/raw/*_lsoa.*"))], 1))
        lists = dict(p.map(_practice, sorted(glob.glob(f"{raw}/gp/raw/*_prac.*")), 4))
    rows = []
    for k in sorted(set(split) | set(lists)):
        if k in split:
            s = split[k].groupby("la").n.sum()
        else:
            g = split[max(q for q in split if q < k)]
            tot = g.groupby("practice_code").n.sum()
            s = (g.n * (lists[k] / tot).reindex(g.practice_code).fillna(0).values).groupby(g.la).sum()
            new = lists[k][~lists[k].index.isin(tot.index)].sum()
            s = s * (1 + new / s.sum())
        when = pd.Timestamp(k + "-01") - pd.Timedelta(days=1)
        rows.append(pd.DataFrame({"la": s.index, "year": when.year, "month": when.month,
                                  "patients": s.round().astype(int).values, "by_home_area": int(k in split)}))
    return pd.concat(rows)


def homes(small, voa, names):
    d = voa.merge(small[["code", "district"]], on="code")
    d["la"] = d.district.map(names)
    b = [c for c in d if c.startswith("bp_")]
    return d.groupby("la")[b + ["all_properties"]].sum().round().astype(int).reset_index()


def main(raw, small, voa, changes):
    os.makedirs(OUT, exist_ok=True)
    off = official(raw)
    names = dict(zip(off.name, off.la))
    small = pd.read_csv(small, usecols=["code", "district", "nation"])
    small["district"] = small.district.replace({"Bristol": "Bristol, City of", "Herefordshire": "Herefordshire, County of",
                                                "Kingston upon Hull": "Kingston upon Hull, City of"})
    miss = set(small[small.nation.isin(["England", "Wales"])].district) - set(names)
    assert not miss, miss
    put = lambda d, n: d.to_csv(os.path.join(OUT, n), index=False)
    put(off, "official.csv.gz")
    dt = deaths(raw)
    dt = dt[dt.la.isin(set(off.la))]
    put(dt, "deaths.csv.gz")
    py = payroll(raw, names)
    put(py, "payroll.csv.gz")
    g = gp(raw, small, pd.read_csv(changes), names)
    put(g, "gp.csv.gz")
    h = homes(small, pd.read_csv(voa), names)
    put(h, "new_homes.csv.gz")
    put(pd.DataFrame(LTIM, columns=["published", "year_to_june", "net"]), "migration_as_published.csv")
    for n, d in (("deaths", dt), ("payroll", py), ("gp", g)):
        c = d.groupby(["year", "month"]).la.nunique()
        print(n, "areas per month", c.min(), c.max(), "from", c.index[0], "to", c.index[-1], "months", len(c))
    print("homes areas", len(h))


if __name__ == "__main__":
    main(*sys.argv[1:5])
