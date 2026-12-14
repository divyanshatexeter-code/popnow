"""popnow v1: household population with a new-homes layer.

For each LSOA i and year t (30 June to 30 June):

    H[i,t] = H[i,t-1] * (1 + r[i])  +  beta * N[i,t](d)  +  noise

  H      household residents (ONS mid-year estimate minus Census 2021 communal
         residents, specification section 2.1 option (a))
  r[i]   background change in existing homes (ageing, smaller households, churn),
         partially pooled across LSOAs
  N(d)   new homes completed in the 12 months to 30 June, shifted back by an
         occupation delay of d months (estimated); see src/new_homes.py
  beta   residents per new home (one district-wide value)
  noise  Student-t; its scale grows with the population and with new building

The back-test is a nowcast: the estimate for 30 June of year Y is made on that
date, so it can use new-home records up to that date, but only ONS estimates up to
the origin year and only VOA build years VOA had published by then.
"""
import arviz as az
import numpy as np
import pandas as pd
import pymc as pm
import pytensor.tensor as pt

from src import new_homes as nh

FIRST_TRAIN_YEAR = 2012
RECENT_YEARS = 5  # homes completed 1-5 years earlier keep adding residents (estates fill up)
NU = 4


def load_truth(path="data/raw/test_valley_lsoa.csv"):
    """Household residents by LSOA and mid-year, plus the inputs used to build it."""
    d = pd.read_csv(path).set_index("code")
    years = list(range(2011, 2026))
    mye = d[[f"mye{y}" for y in years]].set_axis(years, axis=1)
    communal = d.res_Livesinacom
    H = mye.sub(communal, axis=0)
    growth = mye[2021] / mye[2011] - 1
    group = np.where(growth > 0.10, "high_growth", "established")
    info = pd.DataFrame({"communal": communal, "group": group,
                         "communal_share": communal / d.res_TotalAllusu,
                         "pph_census": d.res_Livesinahou / d.hhT}, index=d.index)
    return H, mye, info


def decision_date(year):
    return pd.Period(f"{year}-06", "M")


def _interp_pt(C, i, x):
    k0 = pt.floor(x)
    f = x - k0
    k0 = pt.clip(k0.astype("int64"), 0, C.shape[1] - 2)
    return C[i, k0] * (1 - f) + C[i, k0 + 1] * f


def _interp_np(C, x):
    """C: n x K, x: S draws -> n x S."""
    k0 = np.clip(np.floor(x).astype(int), 0, C.shape[1] - 2)
    f = x - np.floor(x)
    return C[:, k0] * (1 - f) + C[:, k0 + 1] * f


def training_arrays(H, homes, origin):
    years = [t for t in range(FIRST_TRAIN_YEAR, origin + 1)]
    n = len(H)
    i_idx = np.repeat(np.arange(n), len(years))
    t_arr = np.tile(years, n)
    prev = np.array([H.iloc[i][t - 1] for i, t in zip(i_idx, t_arr)], float)
    y = np.array([H.iloc[i][t] for i, t in zip(i_idx, t_arr)], float) - prev
    e_idx = np.array([homes.month_index(f"{t}-06") for t in t_arr], float)
    return i_idx, t_arr, prev, y, e_idx


def build_model(H, homes, origin, pph_prior):
    i_idx, _, prev, y, e_idx = training_arrays(H, homes, origin)
    n = len(H)
    C = pt.as_tensor_variable(homes.cumulative())
    with pm.Model() as model:
        beta = pm.TruncatedNormal("beta", mu=pph_prior, sigma=0.5, lower=0)
        d = pm.TruncatedNormal("delay_months", mu=3, sigma=2, lower=0, upper=11)
        r0 = pm.Normal("r0", 0, 0.01)
        tau_r = pm.HalfNormal("tau_r", 0.01)
        z_r = pm.Normal("z_r", 0, 1, shape=n)
        r = pm.Deterministic("r", r0 + tau_r * z_r)
        log_s0 = pm.Normal("log_s0", np.log(0.015), 0.5)
        tau_s = pm.HalfNormal("tau_s", 0.5)
        z_s = pm.Normal("z_s", 0, 1, shape=n)
        s = pm.Deterministic("s", pt.exp(log_s0 + tau_s * z_s))
        gamma = pm.HalfNormal("gamma", 0.2)  # estates fill up, they do not empty
        omega = pm.HalfNormal("omega", 0.5)
        N = _interp_pt(C, i_idx, e_idx - d) - _interp_pt(C, i_idx, e_idx - 12 - d)
        R = _interp_pt(C, i_idx, e_idx - 12 - d) - _interp_pt(C, i_idx, e_idx - 12 * (1 + RECENT_YEARS) - d)
        mu = prev * r[i_idx] + beta * N + gamma * R
        sigma = pt.sqrt((s[i_idx] * prev) ** 2 + (omega * N) ** 2)
        pm.StudentT("dH", nu=NU, mu=mu, sigma=sigma, observed=y)
    return model, (i_idx, prev, y, e_idx)


def fit(H, homes, origin, pph_prior, draws=1000, tune=1500, seed=0):
    model, arrays = build_model(H, homes, origin, pph_prior)
    with model:
        idata = pm.sample(draws, tune=tune, chains=4, cores=4, target_accept=0.95,
                          random_seed=seed, progressbar=False)
    return model, idata, arrays


def posterior_draws(idata):
    p = idata.posterior
    p = p.to_dataset() if hasattr(p, "to_dataset") else p  # ArviZ 1.x returns a DataTree
    p = p.stack(sample=("chain", "draw"))
    out = {k: p[k].values for k in ["beta", "gamma", "delay_months", "r", "s", "omega"]}
    out["r"], out["s"] = out["r"].reshape(-1, out["beta"].size), out["s"].reshape(-1, out["beta"].size)
    return out


def simulate_years(H_start, homes, start_year, end_year, post, rng):
    """Roll forward year by year from 30 June start_year to 30 June end_year."""
    C = homes.cumulative()
    S = post["beta"].shape[-1]
    level = np.repeat(H_start[:, None], S, axis=1).astype(float)
    d = post["delay_months"]
    for t in range(start_year + 1, end_year + 1):
        e = homes.month_index(f"{t}-06")
        N = _interp_np(C, e - d) - _interp_np(C, e - 12 - d)  # n x S
        R = _interp_np(C, e - 12 - d) - _interp_np(C, e - 12 * (1 + RECENT_YEARS) - d)
        sd = np.sqrt((post["s"] * level) ** 2 + (post["omega"] * N) ** 2)
        level = (level * (1 + post["r"]) + post["beta"] * N + post["gamma"] * R
                 + sd * rng.standard_t(NU, size=level.shape))
    return level


def diagnostics(idata):
    summ = az.summary(idata, var_names=["beta", "gamma", "delay_months", "r0", "tau_r", "r",
                                        "log_s0", "tau_s", "s", "omega"])
    return dict(max_rhat=float(summ.r_hat.max()), min_ess_bulk=float(summ.ess_bulk.min()),
                min_ess_tail=float(summ.ess_tail.min()),
                divergences=int(idata.sample_stats.diverging.sum()))


def posterior_predictive_share(H, homes, origin, post, rng):
    """H5: share of LSOAs whose observed origin-year value lies inside the
    posterior predictive 90% range (one-year step from the year before)."""
    sims = simulate_years(H[origin - 1].values, homes, origin - 1, origin, post, rng)
    lo, hi = np.percentile(sims, [5, 95], axis=1)
    obs = H[origin].values
    return float(((obs >= lo) & (obs <= hi)).mean())


def prior_predictive(H, homes, origin, pph_prior, samples=2000, seed=0):
    """H1: simulated residents per new home and annual LSOA change from the priors."""
    model, arrays = build_model(H, homes, origin, pph_prior)
    with model:
        pri = pm.sample_prior_predictive(samples, random_seed=seed)
    beta = pri.prior["beta"].values.ravel()
    dH = pri.prior_predictive["dH"].values.reshape(samples, -1)
    change = dH / arrays[1][None, :]
    return dict(beta_share_1_to_4=float(((beta >= 1) & (beta <= 4)).mean()),
                change_share_m15_p40=float(((change >= -0.15) & (change <= 0.40)).mean()),
                change_pct_p01=float(np.percentile(change, 1) * 100),
                change_pct_p99=float(np.percentile(change, 99) * 100)), beta, change.ravel()


def monthly_nowcast(H, homes, post, anchor_year, end, rng, provisional_months=5):
    """Roll forward month by month from the 30 June anchor to `end`.

    Returns (district table, LSOA draws at `end`). The central estimate is the
    mean of the draws, so LSOA figures add up exactly to zone and district figures
    (specification H6); medians are kept alongside. Monthly steps use the same
    parameters as the annual model: background change at 1/12 of the annual rate,
    new homes entering after the estimated delay, the estate-fill term spread
    evenly over the year, and noise scaled so that 12 steps match one year.
    """
    C = homes.cumulative()
    S = post["beta"].shape[-1]
    d = post["delay_months"]
    level = np.repeat(H[anchor_year].values[:, None], S, axis=1).astype(float)
    months = pd.period_range(f"{anchor_year}-06", end, freq="M")
    rows = []
    for k, m in enumerate(months):
        if k > 0:
            e = homes.month_index(m)
            n_m = _interp_np(C, e - d) - _interp_np(C, e - 1 - d)
            R = _interp_np(C, e - 12 - d) - _interp_np(C, e - 12 * (1 + RECENT_YEARS) - d)
            sd = np.sqrt((post["s"] * level) ** 2 / 12 + (post["omega"] * n_m) ** 2)
            level = (level * (1 + post["r"]) ** (1 / 12) + post["beta"] * n_m
                     + post["gamma"] * R / 12 + sd * rng.standard_t(NU, size=level.shape))
        tot = level.sum(0)
        if k == 0:
            status = "anchored"
        elif k >= len(months) - provisional_months:
            status = "provisional"
        else:
            status = "estimated"
        rows.append(dict(month=str(m), status=status,
                         household_central=float(tot.mean()),
                         household_median=float(np.median(tot)),
                         household_lo90=float(np.percentile(tot, 5)),
                         household_hi90=float(np.percentile(tot, 95))))
    return pd.DataFrame(rows), level
