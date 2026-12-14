"""Layer C (occupancy evidence): people per home, estimated rather than assumed.

Public-data version: Census 2021 households by accommodation type (TS044) and
household residents (TS001) for every LSOA in Test Valley.

Three passes, a standard test of whether property-type detail improves an estimate:
  Pass 1  one flat district ratio (residents / households)
  Pass 2  property-type ratios pooled across the district (Bayesian)
  Pass 3  property-type ratios plus a local LSOA effect with partial pooling
          (hierarchical Bayesian) - local detail has to earn its place.

Passes 1 and 2 are compared out of sample (10-fold cross-validation).
Pass 3 is reported in sample with credible intervals, flagging the LSOAs whose
occupancy really differs from what their housing mix predicts.
"""
import numpy as np
import pandas as pd
import pymc as pm

TYPES = ["detached", "semi", "terraced", "flat", "caravan"]


def load(path):
    d = pd.read_csv(path)
    out = pd.DataFrame({"code": d.code})
    out["detached"] = d.acc_Detached
    out["semi"] = d.acc_Semidetache
    out["terraced"] = d.acc_Terraced
    out["flat"] = d.acc_Inapurpose + d.acc_Partofaco + d.acc_Partofanot + d.acc_Inacommerc
    out["caravan"] = d.acc_Acaravanor
    out["households"] = d.acc_Total
    out["hh_residents"] = d.res_Livesinahou
    out["communal"] = d.res_Livesinacom
    return out


def fit_pass2(H, P, draws=1000, seed=1):
    """Type ratios shared by every LSOA. P ~ NegBin(mean = sum_t H_t * occ_t)."""
    with pm.Model() as m:
        log_occ = pm.Normal("log_occ", mu=np.log(2.3), sigma=0.5, shape=H.shape[1])
        occ = pm.Deterministic("occ", pm.math.exp(log_occ))
        mu = pm.math.dot(H, occ)
        alpha = pm.HalfNormal("alpha", 2000)
        pm.NegativeBinomial("P", mu=mu, alpha=alpha, observed=P)
        idata = pm.sample(draws, tune=1000, chains=4, random_seed=seed, progressbar=False)
    return idata


def fit_pass3(H, P, draws=1000, seed=2):
    """Type ratios plus a local multiplicative LSOA effect u_l ~ N(0, tau)."""
    n = H.shape[0]
    with pm.Model() as m:
        log_occ = pm.Normal("log_occ", mu=np.log(2.3), sigma=0.5, shape=H.shape[1])
        occ = pm.Deterministic("occ", pm.math.exp(log_occ))
        tau = pm.HalfNormal("tau", 0.2)
        z = pm.Normal("z", 0, 1, shape=n)
        u = pm.Deterministic("u", z * tau)
        mu = pm.math.dot(H, occ) * pm.math.exp(u)
        alpha = pm.HalfNormal("alpha", 5000)
        pm.NegativeBinomial("P", mu=mu, alpha=alpha, observed=P)
        idata = pm.sample(draws, tune=2000, chains=4, target_accept=0.95,
                          random_seed=seed, progressbar=False)
    return idata


def cross_validate(df, k=10, seed=0):
    rng = np.random.default_rng(seed)
    folds = rng.permutation(len(df)) % k
    rows = []
    for f in range(k):
        tr, te = df[folds != f], df[folds == f]
        # Pass 1: one district ratio
        r = tr.hh_residents.sum() / tr.households.sum()
        p1 = te.households * r
        # Pass 2: Bayesian type ratios
        idata = fit_pass2(tr[TYPES].values, tr.hh_residents.values, draws=500, seed=f)
        occ = idata.posterior["occ"].stack(s=("chain", "draw")).values  # types x samples
        alpha = idata.posterior["alpha"].stack(s=("chain", "draw")).values
        mu = te[TYPES].values @ occ
        # posterior predictive: add negative-binomial observation noise
        rng = np.random.default_rng(f)
        p = alpha / (alpha + mu)
        pred = rng.negative_binomial(alpha, p)
        p2 = pred.mean(1)
        lo, hi = np.percentile(pred, [5, 95], axis=1)
        for i, (_, row) in enumerate(te.iterrows()):
            rows.append(dict(code=row.code, actual=row.hh_residents, pass1=p1.iloc[i],
                             pass2=p2[i], pass2_lo90=lo[i], pass2_hi90=hi[i]))
    return pd.DataFrame(rows)


def run(path, outdir):
    df = load(path)
    cv = cross_validate(df)
    for p in ["pass1", "pass2"]:
        cv[p + "_err_pct"] = 100 * (cv[p] - cv.actual) / cv.actual
    cv.to_csv(f"{outdir}/occupancy_cv.csv", index=False)

    full2 = fit_pass2(df[TYPES].values, df.hh_residents.values)
    full3 = fit_pass3(df[TYPES].values, df.hh_residents.values)
    occ2 = full2.posterior["occ"].stack(s=("chain", "draw")).values
    occ3 = full3.posterior["occ"].stack(s=("chain", "draw")).values
    ratios = pd.DataFrame({
        "type": TYPES,
        "households": df[TYPES].sum().values,
        "pass2_mean": occ2.mean(1), "pass2_lo90": np.percentile(occ2, 5, 1),
        "pass2_hi90": np.percentile(occ2, 95, 1),
        "pass3_mean": occ3.mean(1), "pass3_lo90": np.percentile(occ3, 5, 1),
        "pass3_hi90": np.percentile(occ3, 95, 1),
    })
    ratios.to_csv(f"{outdir}/occupancy_ratios.csv", index=False)

    u = full3.posterior["u"].stack(s=("chain", "draw")).values
    loc = df[["code", "households", "hh_residents"]].copy()
    loc["local_effect_pct"] = 100 * (np.exp(u).mean(1) - 1)
    loc["lo90"] = 100 * (np.exp(np.percentile(u, 5, 1)) - 1)
    loc["hi90"] = 100 * (np.exp(np.percentile(u, 95, 1)) - 1)
    loc["clearly_different"] = (loc.lo90 > 0) | (loc.hi90 < 0)
    loc.to_csv(f"{outdir}/occupancy_local_effects.csv", index=False)
    tau = full3.posterior["tau"].values.ravel()
    summary = dict(
        lsoas=len(df), households=int(df.households.sum()),
        hh_residents=int(df.hh_residents.sum()),
        district_ratio=df.hh_residents.sum() / df.households.sum(),
        cv_mape_pass1=cv.pass1_err_pct.abs().mean(),
        cv_mape_pass2=cv.pass2_err_pct.abs().mean(),
        cv_pass2_coverage90=((cv.actual >= cv.pass2_lo90) & (cv.actual <= cv.pass2_hi90)).mean(),
        local_sd_pct=100 * float(np.median(tau)),
        lsoas_clearly_different=int(loc.clearly_different.sum()),
    )
    return summary, cv, ratios, loc
