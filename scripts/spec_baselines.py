"""Reproduce the baseline numbers quoted in docs/specification.md.

Reads the v0 outputs (outputs/backtest_detail.csv, outputs/occupancy_cv.csv) and the
raw extract, splits the back-test into high-growth and established LSOAs, and writes
outputs/spec_baselines.csv. Run from the repository root:

    python scripts/spec_baselines.py

High-growth LSOA (fixed definition, see specification section 6.1): published
population grew by more than 10% between mid-2011 and mid-2021. This uses only data
that was available at every back-test origin from 2021 onward; for origins 2016-2020
it is a reporting group, not a model input, so it does not leak into any forecast.
"""
import pandas as pd

RAW = "data/raw/test_valley_lsoa.csv"
BT = "outputs/backtest_detail.csv"
OCC = "outputs/occupancy_cv.csv"
OUT = "outputs/spec_baselines.csv"
GROWTH_THRESHOLD = 0.10


def main():
    raw = pd.read_csv(RAW)
    raw["growth_2011_2021"] = raw.mye2021 / raw.mye2011 - 1
    raw["group"] = (raw.growth_2011_2021 > GROWTH_THRESHOLD).map(
        {True: "high_growth", False: "established"})

    bt = pd.read_csv(BT).merge(raw[["code", "group"]], on="code")
    bt["inside90"] = (bt.actual >= bt.bayes_lo90) & (bt.actual <= bt.bayes_hi90)
    bt["width90_pct"] = (bt.bayes_hi90 - bt.bayes_lo90) / bt.actual * 100
    for m in ["frozen", "district", "own_trend", "bayes"]:
        bt[f"{m}_signed_pct"] = (bt[m] - bt.actual) / bt.actual * 100

    rows = []
    for (h, g), d in list(bt.groupby(["horizon", "group"])) + [
            ((h, "all"), d) for h, d in bt.groupby("horizon")]:
        r = dict(horizon=h, group=g, n_lsoa_years=len(d), n_lsoas=d.code.nunique())
        for m in ["frozen", "district", "own_trend", "bayes"]:
            r[f"{m}_mape"] = d[f"{m}_ape"].mean()
            r[f"{m}_p90_ape"] = d[f"{m}_ape"].quantile(0.9)
            r[f"{m}_mean_signed_pct"] = d[f"{m}_signed_pct"].mean()
        r["bayes_coverage90"] = d.inside90.mean()
        r["bayes_median_width90_pct"] = d.width90_pct.median()
        rows.append(r)

    occ = pd.read_csv(OCC)
    inside = (occ.actual >= occ.pass2_lo90) & (occ.actual <= occ.pass2_hi90)
    rows.append(dict(horizon=0, group="occupancy_cv_pass2", n_lsoas=len(occ),
                     bayes_coverage90=inside.mean(),
                     bayes_mape=occ.pass2_err_pct.abs().mean()))

    out = pd.DataFrame(rows).round(3)
    out.to_csv(OUT, index=False)
    print(f"high-growth LSOAs: {(raw.group == 'high_growth').sum()} of {len(raw)}")
    print(out.to_string(index=False))


if __name__ == "__main__":
    main()
