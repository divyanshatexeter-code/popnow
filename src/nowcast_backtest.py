"""Sections 5.4, 6 and 8 of the report on public data: does a dynamic, uncertainty-aware
estimate beat a frozen figure, and are its intervals honest?

Data: ONS small-area population estimates (mid-year, 2011-2025) for Test Valley LSOAs.

Rolling-origin back-test: at each origin year T, use only data up to T and predict T+h.
  frozen    : keep the last published figure (what a frozen annual number does)
  district  : last figure x district-wide average growth of the last 5 years
  own_trend : last figure x the LSOA's own average growth (no pooling)
  bayes     : hierarchical Bayesian growth - each LSOA's growth is partially pooled
              towards the district, with a predictive interval
Scored on absolute % error and 90% interval coverage.
Then a monthly nowcast from the latest mid-year estimate to December 2026, flagged provisional.
"""
import numpy as np
import pandas as pd
import pymc as pm

WINDOW = 5


def load(path):
    d = pd.read_csv(path).set_index("code")
    years = list(range(2011, 2026))
    return d[[f"mye{y}" for y in years]].set_axis(years, axis=1)


def fit_growth(P, T, seed=0):
    """P: LSOA x year frame. Fit on log-growth for years T-WINDOW+1..T."""
    yrs = list(range(T - WINDOW + 1, T + 1))
    g = np.log(P[yrs].values / P[[y - 1 for y in yrs]].values)  # n x WINDOW
    n = g.shape[0]
    with pm.Model():
        M = pm.Normal("M", 0, 0.05)
        tau = pm.HalfNormal("tau", 0.2)
        z = pm.Normal("z", 0, 1, shape=n)
        m = pm.Deterministic("m", M + z * tau)
        sigma = pm.HalfNormal("sigma", 0.1, shape=n)
        pm.StudentT("g", nu=4, mu=m[:, None], sigma=sigma[:, None], observed=g)
        idata = pm.sample(500, tune=1500, chains=4, target_accept=0.97,
                          random_seed=seed, progressbar=False)
    post = idata.posterior
    m = post["m"].stack(s=("chain", "draw")).values
    sd = post["sigma"].stack(s=("chain", "draw")).values
    return m, sd, g  # n x S, n x S


def predictive(P_T, m, sigma, h, rng):
    """Simulate h years of growth for each posterior draw."""
    S = m.shape[1]
    steps = m[:, None, :] + sigma[:, None, :] * rng.standard_t(4, size=(m.shape[0], h, S))
    return P_T[:, None] * np.exp(steps.sum(1))  # n x S


def backtest(P, origins=range(2016, 2025), horizons=(1, 3), seed=0):
    rng = np.random.default_rng(seed)
    rows = []
    for T in origins:
        m, sigma, g = fit_growth(P, T, seed=T)
        P_T = P[T].values
        dist_g = np.log(P[T].sum() / P[T - WINDOW].sum()) / WINDOW
        own_g = g.mean(1)
        for h in horizons:
            if T + h > P.columns.max():
                continue
            actual = P[T + h].values
            sims = predictive(P_T, m, sigma, h, rng)
            preds = {
                "frozen": P_T,
                "district": P_T * np.exp(dist_g * h),
                "own_trend": P_T * np.exp(own_g * h),
                "bayes": np.median(sims, 1),
            }
            lo, hi = np.percentile(sims, [5, 95], axis=1)
            for i, code in enumerate(P.index):
                r = dict(code=code, origin=T, horizon=h, actual=actual[i],
                         bayes_lo90=lo[i], bayes_hi90=hi[i])
                for k, v in preds.items():
                    r[k] = v[i]
                    r[k + "_ape"] = 100 * abs(v[i] - actual[i]) / actual[i]
                rows.append(r)
    return pd.DataFrame(rows)


def monthly_nowcast(P, end="2026-12", seed=1):
    """From the latest mid-year (30 June) estimate, roll forward month by month."""
    T = P.columns.max()
    m, sigma, _ = fit_growth(P, T, seed=seed)
    rng = np.random.default_rng(seed)
    months = pd.period_range(f"{T}-06", end, freq="M")
    S = m.shape[1]
    n = len(P)
    # monthly growth draws: annual growth spread evenly over 12 months, annual noise
    annual_noise = sigma[:, None, :] * rng.standard_t(4, size=(n, int(np.ceil(len(months) / 12)) + 1, S))
    out = []
    level = np.repeat(P[T].values[:, None], S, axis=1).astype(float)
    for k, mo in enumerate(months):
        if k > 0:
            yr = (k - 1) // 12
            level = level * np.exp((m + annual_noise[:, yr, :]) / 12)
        tot = level.sum(0)
        out.append(dict(month=str(mo), district_median=np.median(tot),
                        district_lo90=np.percentile(tot, 5), district_hi90=np.percentile(tot, 95),
                        status="published (mid-year)" if k == 0 else "provisional nowcast"))
    lsoa_end = pd.DataFrame({
        "code": P.index, f"mid{T}": P[T].values,
        "dec2026_median": np.median(level, 1),
        "dec2026_lo90": np.percentile(level, 5, 1),
        "dec2026_hi90": np.percentile(level, 95, 1),
    })
    return pd.DataFrame(out), lsoa_end


def frozen_since_census(P, anchor=2011):
    """How far a figure frozen at the last census drifts from the published estimates."""
    rows = []
    for y in P.columns:
        diff = P[y] - P[anchor]
        rows.append(dict(year=y, district_gap=diff.sum(),
                         district_gap_pct=100 * diff.sum() / P[anchor].sum(),
                         lsoas_off_by_10pct=int((diff.abs() / P[anchor] > 0.10).sum())))
    return pd.DataFrame(rows)
