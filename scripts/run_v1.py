"""popnow v1 for Test Valley: back-test against the specification thresholds and a
monthly nowcast. Run from the repository root:

    python scripts/run_v1.py            # full run, about 15 minutes on 4 cores
    python scripts/run_v1.py --quick    # fewer draws, for CI smoke tests

Writes everything to outputs/v1/.
"""
import argparse
import json
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from src import nowcast_backtest as nb  # noqa: E402
from src import new_homes as nh  # noqa: E402
from src import v1_model as v1  # noqa: E402

OUT = "outputs/v1"
ORIGINS = range(2016, 2025)
HORIZONS = (1, 3)
# Nowcast to the current month unless told otherwise (POPNOW_NOWCAST_END=YYYY-MM)
NOWCAST_END = os.environ.get("POPNOW_NOWCAST_END") or str(pd.Period.now("M"))
WRZ = "data/samples/lsoa_wrz_area_share_testvalley.csv"

# Specification section 6.3 (must lines). (metric, group, horizon, low, high)
THRESHOLDS = [
    ("T1", "mape", "all", 1, None, 2.03, "strict"),
    ("T2", "mape", "high_growth", 1, None, 3.50, ""),
    ("T3", "mape", "established", 1, None, 1.40, ""),
    ("T4", "p90_ape", "all", 1, None, 4.50, ""),
    ("T5", "bias", "high_growth", 1, -2.0, 2.0, ""),
    ("T6", "bias", "all", 1, -0.5, 0.5, ""),
    ("T7", "coverage90", "all", 1, 85.0, 97.0, ""),
    ("T8", "coverage90", "high_growth", 1, 80.0, None, ""),
    ("T9", "width90", "all", 1, None, 7.0, ""),
    ("T10", "width90", "high_growth", 1, None, 20.0, ""),
    ("T11", "mape", "all", 3, None, 5.29, ""),
]


def score(df, method, info):
    d = df.merge(info[["group"]], left_on="code", right_index=True)
    rows = []
    for (h, g), x in list(d.groupby(["horizon", "group"])) + [((h, "all"), x) for h, x in d.groupby("horizon")]:
        err = (x[method] - x.actual) / x.actual * 100
        r = dict(method=method, horizon=h, group=g, n=len(x), mape=err.abs().mean(),
                 p90_ape=err.abs().quantile(0.9), bias=err.mean())
        if f"{method}_lo90" in x:
            r["coverage90"] = 100 * ((x.actual >= x[f"{method}_lo90"]) & (x.actual <= x[f"{method}_hi90"])).mean()
            r["width90"] = ((x[f"{method}_hi90"] - x[f"{method}_lo90"]) / x.actual * 100).median()
        rows.append(r)
    return rows


def check_thresholds(scores):
    out = []
    for tid, metric, group, h, lo, hi, strict in THRESHOLDS:
        v = scores.query("method == 'v1' and group == @group and horizon == @h")[metric].iloc[0]
        ok = True
        if lo is not None:
            ok &= v >= lo
        if hi is not None:
            ok &= (v < hi) if strict else (v <= hi)
        rng = f"{'<' if strict else '<='} {hi}" if lo is None else (f">= {lo}" if hi is None else f"{lo} to {hi}")
        out.append(dict(id=tid, metric=metric, group=group, horizon=h, must=rng,
                        v1=round(float(v), 2), result="PASS" if ok else "FAIL"))
    return pd.DataFrame(out)


def main(quick=False):
    os.makedirs(OUT, exist_ok=True)
    draws, tune = (300, 500) if quick else (1000, 1500)
    origins = [2020, 2022] if quick else ORIGINS
    H, mye, info = v1.load_truth()
    raw = pd.read_csv("data/raw/test_valley_lsoa.csv")
    pph = float(raw.res_Livesinahou.sum() / raw.hhT.sum())  # Census 2021 residents per household
    rng = np.random.default_rng(0)

    rows, health = [], []
    for T in origins:
        for mode in ("voa_level", "raw_epc"):
            homes = nh.build(H.index, v1.decision_date(T + 1), mode=mode)
            _, idata, _ = v1.fit(H, homes, T, pph, draws=draws, tune=tune, seed=T)
            post = v1.posterior_draws(idata)
            name = "v1" if mode == "voa_level" else "v1_raw_epc"
            if mode == "voa_level":
                diag = v1.diagnostics(idata)
                diag.update(origin=T, ppc_share_inside90=v1.posterior_predictive_share(H, homes, T, post, rng),
                            beta_mean=float(post["beta"].mean()), gamma_mean=float(post["gamma"].mean()),
                            delay_mean=float(post["delay_months"].mean()), voa_last_year=homes.voa_last_year,
                            scale_recent=homes.scale_recent)
                health.append(diag)
            for h in HORIZONS:
                if T + h > H.columns.max():
                    continue
                hm = homes if h == 1 else nh.build(H.index, v1.decision_date(T + h), mode=mode)
                sims = v1.simulate_years(H[T].values, hm, T, T + h, post, rng)
                lo, med, hi = np.percentile(sims, [5, 50, 95], axis=1)
                for i, code in enumerate(H.index):
                    rows.append(dict(code=code, origin=T, horizon=h, method=name, actual=H[T + h].iloc[i],
                                     pred=med[i], lo90=lo[i], hi90=hi[i]))
        print(f"origin {T} done", flush=True)

    det = pd.DataFrame(rows)
    wide = det.pivot_table(index=["code", "origin", "horizon"], columns="method",
                           values=["pred", "lo90", "hi90", "actual"])
    v1w = pd.DataFrame({"actual": wide[("actual", "v1")]})
    for m in ["v1", "v1_raw_epc"]:
        v1w[m] = wide[("pred", m)]
        v1w[f"{m}_lo90"] = wide[("lo90", m)]
        v1w[f"{m}_hi90"] = wide[("hi90", m)]
    v1w = v1w.reset_index()

    # v0 methods re-run on exactly the same truth (household residents)
    base = nb.backtest(H, origins=origins, horizons=HORIZONS)
    base = base.rename(columns={"bayes_lo90": "bayes_lo90", "bayes_hi90": "bayes_hi90"})
    allm = v1w.merge(base[["code", "origin", "horizon", "frozen", "district", "own_trend", "bayes",
                           "bayes_lo90", "bayes_hi90"]], on=["code", "origin", "horizon"])
    allm.to_csv(f"{OUT}/backtest_detail.csv", index=False)

    scores = pd.DataFrame(sum([score(allm, m, info) for m in
                               ["v1", "v1_raw_epc", "frozen", "district", "own_trend", "bayes"]], []))
    scores.round(3).to_csv(f"{OUT}/backtest_scores.csv", index=False)
    thr = check_thresholds(scores)
    thr.to_csv(f"{OUT}/thresholds.csv", index=False)
    pd.DataFrame(health).round(4).to_csv(f"{OUT}/model_health.csv", index=False)

    # Prior predictive check (H1) on the latest origin's design
    homes_last = nh.build(H.index, v1.decision_date(max(origins) + 1))
    h1, beta_pri, change_pri = v1.prior_predictive(H, homes_last, max(origins), pph)

    # Error by origin year, to show where it comes from
    by_year = (allm.query("horizon == 1").merge(info[["group"]], left_on="code", right_index=True)
               .assign(v1_ape=lambda d: (d.v1 - d.actual).abs() / d.actual * 100,
                       own_ape=lambda d: (d.own_trend - d.actual).abs() / d.actual * 100)
               .groupby(["origin", "group"])[["v1_ape", "own_ape"]].mean().round(2).unstack())
    by_year.to_csv(f"{OUT}/backtest_by_origin.csv")

    # Monthly nowcast from the latest anchor
    anchor = int(H.columns.max())
    homes_now = nh.build(H.index, NOWCAST_END, fill_to=NOWCAST_END)
    _, idata, _ = v1.fit(H, homes_now, anchor, pph, draws=draws, tune=tune, seed=anchor)
    post = v1.posterior_draws(idata)
    diag_now = v1.diagnostics(idata)
    monthly, level = v1.monthly_nowcast(H, homes_now, post, anchor, NOWCAST_END, rng)
    communal = float(info.communal.sum())
    monthly["new_homes_data"] = np.where(
        pd.PeriodIndex(monthly.month, freq="M") <= homes_now.epc_last_month,
        "recorded", "extrapolated from last 12 months")
    monthly["communal_held_at_census"] = communal
    monthly["total_central"] = monthly.household_central + communal
    monthly.to_csv(f"{OUT}/monthly_nowcast_district.csv", index=False)

    lsoa = pd.DataFrame({
        "code": H.index, "group": info.group.values, f"household_mid{anchor}": H[anchor].values,
        "household_central": level.mean(1), "household_median": np.median(level, 1), "household_lo90": np.percentile(level, 5, 1),
        "household_hi90": np.percentile(level, 95, 1), "communal": info.communal.values})
    lsoa["total_central"] = lsoa.household_central + lsoa.communal
    lsoa["household_rounded"] = (lsoa.household_central / 10).round() * 10
    lsoa.to_csv(f"{OUT}/lsoa_nowcast_{NOWCAST_END}.csv", index=False)

    # Proxy water resource zones: each LSOA goes whole to the zone covering most of its area
    wrz = pd.read_csv(WRZ).sort_values("area_share_approx").drop_duplicates("lsoa21cd", keep="last")
    zone_of = wrz.set_index("lsoa21cd").reindex(H.index)
    zone_rows = []
    for z, idx in zone_of.groupby("rzcode").groups.items():
        pos = H.index.get_indexer(idx)
        tot = level[pos].sum(0)
        zone_rows.append(dict(rzcode=z, wrz_name=zone_of.loc[idx[0], "wrz_name"], n_lsoas=len(pos),
                              household_central=tot.mean(), household_median=np.median(tot),
                              household_lo90=np.percentile(tot, 5), household_hi90=np.percentile(tot, 95),
                              household_rounded=round(tot.mean() / 100) * 100))
    pd.DataFrame(zone_rows).to_csv(f"{OUT}/proxy_zone_nowcast_{NOWCAST_END}.csv", index=False)

    summary = dict(
        run="quick" if quick else "full", origins=list(origins), draws=draws,
        thresholds=thr.to_dict(orient="records"),
        all_must_pass=bool((thr.result == "PASS").all()),
        prior_predictive=h1, nowcast_fit_health=diag_now,
        health_all_pass=dict(
            H2_rhat=bool(max(h["max_rhat"] for h in health) <= 1.01),
            H3_ess=bool(min(min(h["min_ess_bulk"], h["min_ess_tail"]) for h in health) >= 400),
            H4_divergences=bool(sum(h["divergences"] for h in health) == 0),
            H5_ppc=bool(all(0.85 <= h["ppc_share_inside90"] <= 0.97 for h in health))),
        nowcast=dict(month=NOWCAST_END, **{k: float(v) for k, v in monthly.iloc[-1].items()
                                           if k not in ("month", "status", "new_homes_data")},
                     voa_last_year=homes_now.voa_last_year, epc_last_month=str(homes_now.epc_last_month),
                     scale_recent=homes_now.scale_recent))
    json.dump(summary, open(f"{OUT}/summary.json", "w"), indent=2, default=float)
    print(thr.to_string(index=False))
    print(json.dumps(summary["health_all_pass"]), json.dumps(h1))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true")
    main(**vars(ap.parse_args()))
