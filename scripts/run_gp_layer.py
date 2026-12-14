"""Add the GP registration layer to a finished v1 back-test and score it.

Run after scripts/run_v1.py, from the repository root:

    python scripts/run_gp_layer.py --district test_valley
    python scripts/run_gp_layer.py --district brighton_hove

Reads <out>/backtest_detail.csv and writes, in the same folder:
  gp_backtest_detail.csv   v1, GP-ratio and blended ("v1_gp") estimates per LSOA
  gp_backtest_scores.csv   scores for v1, gp_ratio and v1_gp
  gp_thresholds.csv        T1-T11 for v1_gp (same thresholds as the district's v1 run)
  gp_weights.csv           blend weight chosen at each origin (from earlier origins only)
  gp_latest.csv            GP growth April 2025 -> latest April and July, by LSOA
  gp_summary.json
"""
import argparse
import json
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scripts.run_v1 import DISTRICTS, THRESHOLDS, check_thresholds, restate_thresholds, score  # noqa: E402
from src import gp_layer as gpl  # noqa: E402
from src import v1_model as v1  # noqa: E402

GP_PATH = "data/raw/gp_lsoa_apr_jul_2016_2026.csv"


def main(district="test_valley"):
    cfg = DISTRICTS[district]
    out = cfg["out"]
    H, _, info = v1.load_truth(cfg["data"])
    gp_apr = gpl.load_gp(GP_PATH, month=4)
    det = pd.read_csv(f"{out}/backtest_detail.csv")
    origins = sorted(det.origin.unique())
    horizons = sorted(det.horizon.unique())
    ratio = gpl.ratio_estimates(H, gp_apr, origins, horizons)
    d = det.merge(ratio, on=["code", "origin", "horizon"], how="left")
    d["group"] = d.code.map(info.group)
    d = gpl.combine(d)
    d.to_csv(f"{out}/gp_backtest_detail.csv", index=False)

    methods = ["v1", "gp_ratio", "v1_gp", "frozen", "district", "own_trend", "bayes"]
    scores = pd.DataFrame(sum([score(d.drop(columns="group"), m, info) for m in methods], []))
    scores.round(3).to_csv(f"{out}/gp_backtest_scores.csv", index=False)

    thresholds = THRESHOLDS if cfg["thresholds"] == "spec" else restate_thresholds(scores)
    as_v1 = scores[scores.method == "v1_gp"].assign(method="v1")
    thr = check_thresholds(as_v1, thresholds).rename(columns={"v1": "v1_gp"})
    thr_v1 = check_thresholds(scores[scores.method == "v1"], thresholds)
    thr["v1"] = thr_v1.v1.values
    thr["v1_result"] = thr_v1.result.values
    thr.to_csv(f"{out}/gp_thresholds.csv", index=False)

    w = d.groupby(["group", "horizon", "origin"]).w_gp.first().unstack("origin")
    w.to_csv(f"{out}/gp_weights.csv")

    # Latest GP movement after the last ONS anchor (mid-2025), for the nowcast cross-check
    gp_jul = gpl.load_gp(GP_PATH, month=7)
    anchor = int(H.columns.max())
    latest = pd.DataFrame({"code": H.index, "group": info.group.values})
    for lab, g, y in [("apr", gp_apr, anchor + 1), ("jul", gp_jul, anchor + 1)]:
        latest[f"gp_growth_{lab}{anchor}_to_{lab}{y}"] = [gpl.gp_ratio(g, c, anchor, y) - 1 for c in H.index]
    latest.round(4).to_csv(f"{out}/gp_latest.csv", index=False)

    def tot(g, y):
        return float(g.reindex([c for c in H.index if c in g.index])[y].sum())

    s = scores.query("group == 'all'").set_index(["method", "horizon"]).mape.round(3)
    summary = dict(
        district=cfg["name"],
        mape_all={f"{m}_h{h}": float(v) for (m, h), v in s.items() if m in ("v1", "gp_ratio", "v1_gp")},
        thresholds_v1_gp_pass=int((thr.result == "PASS").sum()),
        thresholds_v1_pass=int((thr.v1_result == "PASS").sum()),
        thresholds_total=len(thr),
        gp_district_total_2021_lsoas={f"{lab}{y}": tot(g, y) for lab, g in (("apr", gp_apr), ("jul", gp_jul))
                                      for y in (anchor, anchor + 1)},
        household_mid_anchor=float(H[anchor].sum()),
    )
    json.dump(summary, open(f"{out}/gp_summary.json", "w"), indent=2)
    print(thr.to_string(index=False))
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--district", default="test_valley", choices=sorted(DISTRICTS))
    main(**vars(ap.parse_args()))
