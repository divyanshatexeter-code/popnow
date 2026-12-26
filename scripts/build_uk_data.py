"""Turn the official small-area downloads into one table: data/uk/uk_small_area_population.csv.gz

    python scripts/build_uk_data.py DOWNLOAD_DIR

DOWNLOAD_DIR must hold (sources and links: docs/uk_model.md):
  nomis/p*.csv      ONS small-area estimates, 2021 LSOAs, mid-2011 to mid-2025 (Nomis NM_2014_1)
  nrs/x/SAPE *.xlsx NRS small-area estimates, 2022 data zones, mid-2011 to mid-2024
  nisra/dz25.xlsx   NISRA mid-2025 estimates, 2021 data zones, mid-2021 to mid-2025
  nisra/shp/DZ2021.dbf  NISRA data zone to local government district names
"""
import glob
import re
import sys
from concurrent.futures import ProcessPoolExecutor

import openpyxl
import pandas as pd
from dbfread import DBF

OUT = "data/uk/uk_small_area_population.csv.gz"

# Districts merged in April 2023. LSOA names carry the older names; ONS's admin-based
# estimates use April 2023 boundaries, so the merged name is used throughout.
MERGED = {
    "Cumberland": ["Allerdale", "Carlisle", "Copeland"],
    "Westmorland and Furness": ["Barrow-in-Furness", "Eden", "South Lakeland"],
    "North Yorkshire": ["Craven", "Hambleton", "Harrogate", "Richmondshire", "Ryedale", "Scarborough", "Selby"],
    "Somerset": ["Mendip", "Sedgemoor", "Somerset West and Taunton", "South Somerset"],
}
TO_2023 = {old: new for new, olds in MERGED.items() for old in olds}


def scotland_year(args):
    path, year = args
    ws = openpyxl.load_workbook(path, read_only=True)[str(year)]
    return [(r[0], r[1], r[3], year, r[5]) for r in ws.iter_rows(max_col=6, values_only=True)
            if r[0] and str(r[0]).startswith("S01") and r[4] == "Persons"]


def main(d):
    ew = pd.concat([pd.read_csv(f) for f in glob.glob(f"{d}/nomis/p*.csv")])
    ew.columns = ["year", "code", "name", "pop"]
    ew["district"] = ew.name.str.replace(r" \d{3}[A-Z]+$", "", regex=True).replace(TO_2023)
    ew["nation"] = ew.code.str[0].map({"E": "England", "W": "Wales"})

    jobs = [(f, int(re.search(r"(\d{4})\.xlsx$", f).group(1))) for f in glob.glob(f"{d}/nrs/x/SAPE *.xlsx")]
    with ProcessPoolExecutor(4) as ex:
        sc = pd.DataFrame(sum(ex.map(scotland_year, jobs), []), columns=["code", "name", "district", "year", "pop"])
    sc["nation"] = "Scotland"

    ni = pd.read_excel(f"{d}/nisra/dz25.xlsx", sheet_name="Flat")[["Area_Code", "Year", "MYE"]]
    ni.columns = ["code", "year", "pop"]
    lk = pd.DataFrame(iter(DBF(f"{d}/nisra/shp/DZ2021.dbf"))).set_index("DZ2021_cd")
    ni["name"] = ni.code.map(lk.DZ2021_nm)
    ni["district"] = ni.code.map(lk.LGD2014_nm)
    ni["nation"] = "Northern Ireland"

    a = pd.concat([ew, sc, ni])
    assert not a.duplicated(["code", "year"]).any() and a.notna().all().all()
    w = a.pivot(index=["code", "name", "district", "nation"], columns="year", values="pop")
    w.columns = [f"mye{y}" for y in w.columns]
    w.astype("Int64").reset_index().to_csv(OUT, index=False)
    print(w.groupby("nation").agg(["count", "sum"]).T.unstack().to_string())


if __name__ == "__main__":
    main(sys.argv[1])
