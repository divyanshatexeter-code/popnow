"""Registered GP patients by LSOA for England, April 2016 to April 2026.

    python scripts/build_gp_uk.py DOWNLOAD_DIR

Source: NHS England Digital, Patients Registered at a GP Practice, April LSOA files (links in
docs/uk_model.md). Files use 2011 LSOAs to April 2024 and 2021 LSOAs from April 2025; the
April 2025 release has both. Counts are kept on the boundaries they were published on.
"""
import sys

import pandas as pd

d, out = sys.argv[1], []
for y in list(range(2016, 2027)) + ["2025o"]:
    path = f"{d}/2016t.csv" if y == 2016 else f"{d}/x{y}/gp-reg-pat-prac-lsoa-all.csv"
    f = pd.read_csv(path, low_memory=False)
    f.columns = [c.strip().upper().replace(" ", "_") for c in f.columns]
    n = "ALL_PATIENTS" if y == 2016 else "NUMBER_OF_PATIENTS"
    s = f[f.LSOA_CODE.astype(str).str.match(r"E01\d{6}$")].groupby("LSOA_CODE")[n].sum()
    print(y, len(s), int(s.sum()), "left out (no English LSOA):", int(f[n].sum() - s.sum()))
    out.append(s.rename("gp2025_on_2011" if y == "2025o" else f"gp{y}"))
pd.concat(out, axis=1).rename_axis("code").sort_index().astype("Int64").to_csv("data/uk/gp_april_lsoa.csv.gz")
