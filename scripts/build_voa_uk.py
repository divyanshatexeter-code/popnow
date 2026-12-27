"""New homes by build year for every 2021 LSOA in England and Wales.

    python scripts/build_voa_uk.py CTSOP4_1_2026_03_31.csv

Source: VOA Council Tax stock of properties 2026, table CTSOP4.1 (Open Government Licence).
Counts are rounded to 10; counts below 5 are published as [c] and stored here as 2.5.
"""
import sys

import pandas as pd

YEARS = range(2009, 2026)
d = pd.read_csv(sys.argv[1], encoding="utf-8-sig", low_memory=False)
d = d[(d.geography == "LSOA") & (d.band == "All")].set_index("ecode")
cols = [f"bp_{y}" for y in YEARS]
raw = d[cols + ["all_properties"]].astype(str).apply(lambda s: s.str.strip())
print("non-numeric markers:", sorted(set(raw.values.ravel()) - {x for x in set(raw.values.ravel()) if x.isdigit()}))
out = raw.replace({"[c]": "2.5", "c": "2.5"}).apply(pd.to_numeric)
out.index.name = "code"
assert out.index.is_unique and out.notna().all().all()
print(len(out), out[cols].sum().round().to_dict())
out.to_csv("data/uk/voa_new_homes_lsoa_2026.csv.gz")
