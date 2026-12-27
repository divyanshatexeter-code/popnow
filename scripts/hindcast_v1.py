"""Month-by-month re-run of the v1 district model since Census 2021.

    python scripts/hindcast_v1.py test_valley
    python scripts/hindcast_v1.py brighton_hove

For each ONS mid-year o (2019 to 2025) the model is fitted once, on ONS figures up to o and
new-home records as known in June o. Each later month is then estimated with the new-home
records known in that month. ONS figures are today's revised series, not first releases.
Household residents only. Writes outputs/hindcast/v1_<district>_{total,june_areas}.csv.
"""
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scripts.run_v1 import DISTRICTS  # noqa: E402
from src import new_homes as nh  # noqa: E402
from src import v1_model as v1  # noqa: E402

OUT = "outputs/hindcast"
ANCHORS = range(2019, 2026)
MAX_MONTHS = 30          # enough for both tracks in scripts/hindcast_uk.py
FIRST, LAST = pd.Period("2021-03", "M"), pd.Period("2026-12", "M")


def main(district):
    cfg = DISTRICTS[district]
    os.makedirs(OUT, exist_ok=True)
    H, _, _ = v1.load_truth(cfg["data"])
    raw = pd.read_csv(cfg["data"])
    pph = float(raw.res_Livesinahou.sum() / raw.hhT.sum())
    args = dict(epc_path=cfg["epc"], voa_path=cfg["voa"], district=cfg["code"])
    f_tot, f_health, f_area = (f"{OUT}/v1_{district}_{x}.csv" for x in ("total", "health", "june_areas"))
    totals, areas, health = [], [], []
    if os.path.exists(f_health):  # carry on after an interrupted run
        totals = pd.read_csv(f_tot).to_dict("records")
        health = pd.read_csv(f_health).to_dict("records")
        areas = [pd.read_csv(f_area)]
    done = {int(x["anchor"]) for x in health}
    for o in [a for a in ANCHORS if a not in done]:
        homes = nh.build(H.index, v1.decision_date(o), **args)
        _, idata, _ = v1.fit(H, homes, o, pph, seed=o)
        post = v1.posterior_draws(idata)
        health.append(dict(anchor=o, **v1.diagnostics(idata)))
        for k in range(1, MAX_MONTHS + 1):
            m = pd.Period(f"{o}-06", "M") + k
            if not FIRST <= m <= LAST:
                continue
            hm = nh.build(H.index, m, fill_to=str(m), **args)
            tab, draws = v1.monthly_nowcast(H, hm, post, o, str(m), np.random.default_rng(o * 100 + k))
            last = tab.iloc[-1]
            totals.append(dict(month=str(m), anchor=o, months_ahead=k, pred=last.household_central,
                               lo90=last.household_lo90, hi90=last.household_hi90))
            if m.month == 6 and m.year in H.columns:
                lo, mid, hi = np.percentile(draws, [5, 50, 95], axis=1)
                areas.append(pd.DataFrame(dict(code=H.index, month=str(m), anchor=o, months_ahead=k, pred=mid,
                                               lo90=lo, hi90=hi, actual=H[m.year].values, frozen=H[o].values)))
        pd.DataFrame(totals).round(1).to_csv(f_tot, index=False)
        pd.concat(areas).round(1).to_csv(f_area, index=False)
        pd.DataFrame(health).round(4).to_csv(f_health, index=False)  # last: marks the year as done
        print(district, "anchor", o, "done", flush=True)


if __name__ == "__main__":
    main(sys.argv[1])
