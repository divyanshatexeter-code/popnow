"""Monthly population for every UK local authority, from many imperfect public sources.

Two linked parts:

1. A national account: last official total + births - deaths + net migration as ONS published it at the time.
2. For each authority, its share of its nation. This is a hidden monthly quantity with five parts:
       s  log share of the nation's residents
       g  monthly pace of net migration relative to the nation (drifts, and is pulled towards new-home building)
       r  the share as the GP register would show it: it catches up with s at rate kappa (the recording delay)
       c  GP coverage: how far the register over- or under-counts here relative to the nation (drifts)
       p  the same for payrolled jobs (drifts)
   Each source is a noisy reading of the hidden share with its own bias, delay and error:
       official mid-year estimate = s + error
       GP register                = r + c + error
       payrolled jobs             = lambda * s + p + error
   Births and deaths move s directly.

Given the global settings the model is linear and Gaussian, so the hidden values are integrated out exactly
(Kalman filter). The settings themselves get priors and are estimated by their posterior mode for the back-test
and by MCMC for the published estimate.

Because GP and payroll enter relative to the national total, a national step in either (such as the 2026 GP list
cleaning, or furlough) does not move the estimate; only local differences do.
"""
import os

import numpy as np
import pandas as pd
from numba import njit
from scipy.optimize import minimize

DATA = os.path.join(os.path.dirname(__file__), "..", "data", "multi")
Y0 = 2011  # month 0 is June 2011
NS = 5
PARAMS = ["q_s", "q_g", "q_c", "q_p", "sd_official", "sd_gp", "sd_payroll", "phi", "kappa", "beta", "lam"]
# Priors on the transformed scale: log for the spreads, logit for phi and kappa, natural for beta and lambda.
PRIOR_MEAN = np.array([np.log(3e-4), np.log(1e-4), np.log(1e-3), np.log(2e-3), np.log(5e-4), np.log(5e-4),
                       np.log(1e-3), 3.5, -1.1, 0.5, 1.0])
PRIOR_SD = np.array([1.0, 1.0, 1.0, 1.0, 0.7, 0.0, 0.0, 1.0, 0.0, 0.5, 0.0])
# A prior spread of 0 means the setting is an assumption, not an estimate:
#   kappa 0.25   people take about three months on average to reach the GP register, (1 - kappa) / kappa
#   lambda 1     1% more residents goes with 1% more payrolled residents
#   sd_gp 0.05%, sd_payroll 0.1%   month-to-month reading error; the data cannot separate it from drift in
#                coverage (q_c, q_p), which is estimated
# In earlier versions these were estimated. kappa and lambda went to values with no sensible meaning, the sampler
# did not settle, and the back-test was slightly worse.
SOURCES = ("gp", "payroll", "homes")


def month(year, m):
    return (year - Y0) * 12 + (m - 6)


def label(t):
    k = 5 + t
    return f"{Y0 + k // 12}-{k % 12 + 1:02d}"


def load():
    rd = lambda n: pd.read_csv(os.path.join(DATA, n))
    d = {"official": rd("official.csv.gz"), "deaths": rd("deaths.csv.gz"), "gp": rd("gp.csv.gz"),
         "payroll": rd("payroll.csv.gz"), "homes": rd("new_homes.csv.gz"), "ltim": rd("migration_as_published.csv")}
    d["official"] = d["official"].sort_values("la").reset_index(drop=True)
    return d


def _grid(df, col, las, T):
    out = np.full((len(las), T + 1), np.nan)
    t = month(df.year.values, df.month.values)
    i = pd.Index(las).get_indexer(df.la)
    ok = (i >= 0) & (t >= 0) & (t <= T)
    out[i[ok], t[ok]] = df[col].values[ok]
    return out


def _relative(x, nation):
    """Log share of the nation's total, month by month."""
    out = np.full_like(x, np.nan)
    for n in np.unique(nation):
        k = nation == n
        full = np.isfinite(x[k]).all(0)
        out[np.ix_(k, full)] = np.log(x[np.ix_(k, full)] / x[np.ix_(k, full)].sum(0))
    return out


def _deseason(y):
    """Remove each area's usual calendar-month pattern (students, for instance), using only the data given."""
    d = pd.DataFrame(y.T).interpolate(limit_area="inside")
    dev = d - d.rolling(13, center=True, min_periods=13).mean()
    mon = np.arange(len(d)) % 12
    n = dev.notna().groupby(mon).sum()
    s = dev.groupby(mon).mean().fillna(0) * (n / (n + 1))
    return y - (s - s.mean()).values[mon].T


def _unrest(y):
    """How much more areas diverge than usual in each month: 1 in normal times, larger when a register is being
    cleaned area by area or a shock hits. Real-time: each month is compared with the median month so far."""
    d = pd.DataFrame(y.T).interpolate(limit_area="inside").diff(3)
    mad = (d.sub(d.median(axis=1), axis=0)).abs().median(axis=1)
    w = (mad / mad.median()).clip(lower=1).fillna(1)
    return np.minimum(w.values, 6.0) ** 2


def prepare(d, anchor, year_end, use=SOURCES, months_known=11):
    """Everything known at the end of December `year_end`, with official estimates up to mid-`anchor`."""
    o = d["official"]
    las, nation = o.la.values, o.nation.values
    T = month(year_end, 12)
    known = month(year_end, months_known)
    n_la = len(las)
    pop = np.full((n_la, T + 1), np.nan)
    for y in range(Y0, anchor + 1):
        pop[:, month(y, 6)] = o[f"population_{y}"]
    last = o[f"population_{anchor}"].values.astype(float)
    nat_ix = pd.Index(np.unique(nation)).get_indexer(nation)
    size = lambda v: np.bincount(nat_ix, v)[nat_ix]

    # Births and deaths per resident per month, relative to the nation.
    dg = d["deaths"]
    dm = _grid(dg, "deaths", las, T)
    b = np.zeros((n_la, T + 1))
    de = np.zeros((n_la, T + 1))
    ref = np.zeros((n_la, T + 1))
    for t in range(1, T + 1):
        fy = Y0 + (t + 11) // 12  # year to June that month t falls in
        y = min(fy, anchor)
        ref[:, t] = o[f"population_{y - 1}"] if fy <= anchor else last
        b[:, t] = o[f"births_{y}"] / 12
        de[:, t] = o[f"deaths_{y}"] / 12
        if fy > anchor:
            src = dm[:, t] if t <= known else (dm[:, t - 12] + dm[:, t - 24]) / 2
            de[:, t] = np.where(np.isfinite(src), src, de[:, t])
    nc = (b - de) / np.where(ref > 0, ref, 1)
    nc[:, 1:] -= (np.apply_along_axis(size, 0, (b - de)[:, 1:]) / np.apply_along_axis(size, 0, ref[:, 1:]))

    gp = _grid(d["gp"], "patients", las, T)
    pay = _grid(d["payroll"], "jobs", las, T)
    gp[:, known + 1:] = np.nan
    pay[:, known + 1:] = np.nan
    y = np.full((n_la, T + 1, 3), np.nan)
    y[:, :, 0] = _relative(pop, nation)
    wc = np.ones(T + 1)
    wp = np.ones(T + 1)
    if "gp" in use:
        e = nation == "E"
        g = _deseason(_relative(gp[e], nation[e]))
        y[e, :, 1] = g
        wc = _unrest(g)
    if "payroll" in use:
        y[:, :, 2] = _relative(pay, nation)
        wp = _unrest(y[:, :, 2])

    # New homes: share of today's stock built in the two latest complete calendar years known at the time.
    h = np.zeros((n_la, T + 1))
    if "homes" in use:
        hm = d["homes"].set_index("la").reindex(las)
        for t in range(1, T + 1):
            fy = min(Y0 + (t + 11) // 12, year_end)
            for by in (fy - 1, fy - 2):
                by = max(by, 2009)
                rate = (hm[f"bp_{by}"] / hm.all_properties).values
                for n in ("E", "W"):
                    k = nation == n
                    nat = hm[f"bp_{by}"].values[k].sum() / hm.all_properties.values[k].sum()
                    h[k, t] += 0.5 * (rate[k] * (0.009 / nat) - 0.009) / 12

    # Some areas are simply more volatile. Pool each area's own history towards the typical area.
    yrs = np.arange(Y0 + 1, anchor + 1)
    mig = np.stack([(o[f"population_{q}"] - o[f"population_{q-1}"] - o[f"births_{q}"] + o[f"deaths_{q}"])
                    / o[f"population_{q-1}"] for q in yrs], 1)
    mig = mig - np.stack([np.median(mig[nation == n], 0) for n in nation])
    dv = np.diff(mig, axis=1) ** 2
    var = np.minimum(dv, 25 * np.median(dv)).mean(1)
    scale = np.sqrt((6 + dv.shape[1] * var / np.median(var)) / (6 + dv.shape[1]))
    return {"las": las, "nation": nation, "T": T, "y": y, "nc": nc, "h": h, "wc": wc, "wp": wp,
            "scale": scale, "anchor": anchor, "year_end": year_end, "last": last}


def free_settings(m):
    """Positions of the settings to estimate. beta only matters when new homes are used."""
    return np.array([k for k in range(len(PARAMS)) if PRIOR_SD[k] > 0 and (k != 9 or np.any(m["h"]))])


def full(x, m):
    z = PRIOR_MEAN.copy()
    z[free_settings(m)] = x
    return z


def natural(z):
    p = np.empty(len(z))
    p[:7] = np.exp(z[:7])
    p[7:9] = 1 / (1 + np.exp(-z[7:9]))
    p[9:] = z[9:]
    return p


@njit(cache=True, fastmath=False)
def _filter(y, nc, h, wc, wp, scale, p, keep, m_s, v_s, m_g):
    """Log likelihood of the official estimates, each predicted from earlier official estimates and from the monthly
    sources up to that date, summed over areas. GP and payroll condition the prediction but are not themselves
    scored: scoring them would tune the model to month-to-month register noise. With keep, also smoothed mean and variance of s, and mean of g."""
    n, T1, _ = y.shape
    qs, qg, qc, qp, r0, r1, r2, phi, kap, beta, lam = p
    R = np.array([r0 * r0, r1 * r1, r2 * r2])
    Z = np.zeros((3, NS))
    Z[0, 0] = 1.0
    Z[1, 2] = 1.0
    Z[1, 3] = 1.0
    Z[2, 0] = lam
    Z[2, 4] = 1.0
    A = np.zeros((NS, NS))
    A[0, 0] = 1.0; A[0, 1] = 1.0
    A[1, 1] = phi
    A[2, 0] = kap; A[2, 1] = kap; A[2, 2] = 1 - kap
    A[3, 3] = 1.0; A[4, 4] = 1.0
    one, two = np.array([0, 2, 0]), np.array([0, 3, 4])
    PZ, K = np.zeros(NS), np.zeros(NS)
    ll = 0.0
    a_s = np.zeros((T1, NS)); P_s = np.zeros((T1, NS, NS))
    K_s = np.zeros((T1, 3, NS)); v_o = np.zeros((T1, 3)); F_o = np.zeros((T1, 3))
    for i in range(n):
        a = np.zeros(NS); P = np.zeros((NS, NS))
        a[0] = y[i, 0, 0]; a[2] = a[0]; a[4] = (1 - lam) * a[0]
        P[0, 0] = R[0]; P[2, 2] = R[0]; P[0, 2] = R[0]; P[2, 0] = R[0]
        P[1, 1] = 1e-6; P[3, 3] = 0.25; P[4, 4] = 0.25
        sc2 = scale[i] * scale[i]
        for t in range(T1):
            if t > 0:
                # a = A a and P = A P A', written out because A is mostly zeros
                a[0] += a[1] + nc[i, t]
                a[2] += kap * (a[0] - a[2])
                a[1] = phi * a[1] + (1 - phi) * beta * h[i, t]
                for k in range(NS):
                    P[0, k] += P[1, k]
                    P[2, k] = (1 - kap) * P[2, k] + kap * P[0, k]
                    P[1, k] *= phi
                for k in range(NS):
                    P[k, 0] += P[k, 1]
                    P[k, 2] = (1 - kap) * P[k, 2] + kap * P[k, 0]
                    P[k, 1] *= phi
                q = qs * qs * sc2
                P[0, 0] += q; P[0, 2] += kap * q; P[2, 0] += kap * q; P[2, 2] += kap * kap * q
                P[1, 1] += qg * qg * sc2
                P[3, 3] += qc * qc * wc[t]
                P[4, 4] += qp * qp * wp[t]
            if keep:
                a_s[t] = a; P_s[t] = P
            for j in (1, 2, 0):
                F_o[t, j] = 0.0
                if t == 0 or np.isnan(y[i, t, j]):
                    continue
                u, w = one[j], two[j]  # each source reads at most two hidden parts
                zu, zw = Z[j, u], (Z[j, w] if w != u else 0.0)
                for k in range(NS):
                    PZ[k] = P[k, u] * zu + P[k, w] * zw
                F = zu * PZ[u] + zw * PZ[w] + R[j]
                v = y[i, t, j] - zu * a[u] - zw * a[w]
                for k in range(NS):
                    K[k] = PZ[k] / F
                    a[k] += K[k] * v
                for k in range(NS):
                    for l in range(NS):
                        P[k, l] -= K[k] * PZ[l]
                if j == 0:
                    ll -= 0.5 * (np.log(2 * np.pi * F) + v * v / F)
                if keep:
                    K_s[t, j] = K; v_o[t, j] = v; F_o[t, j] = F
        if keep:
            r = np.zeros(NS); N = np.zeros((NS, NS))
            for t in range(T1 - 1, -1, -1):
                for j in (0, 2, 1):
                    if F_o[t, j] > 0:
                        L = np.eye(NS) - np.outer(K_s[t, j], Z[j])
                        r = Z[j] * v_o[t, j] / F_o[t, j] + L.T @ r
                        N = np.outer(Z[j], Z[j]) / F_o[t, j] + L.T @ N @ L
                m = a_s[t] + P_s[t] @ r
                V = P_s[t] - P_s[t] @ N @ P_s[t]
                m_s[i, t] = m[0]; m_g[i, t] = m[1]; v_s[i, t] = V[0, 0]
                r = A.T @ r
                N = A.T @ N @ A
    return ll


_E = np.zeros((1, 1))


def log_post(x, m):
    """x: the free settings only, on the transformed scale."""
    f = free_settings(m)
    d = (x - PRIOR_MEAN[f]) / PRIOR_SD[f]
    if np.any(np.abs(d) > 8):
        return -1e12
    v = _filter(m["y"], m["nc"], m["h"], m["wc"], m["wp"], m["scale"], natural(full(x, m)), False, _E, _E, _E)
    return (v if np.isfinite(v) else -1e12) - 0.5 * np.sum(d ** 2)


def fit_mode(m):
    r = minimize(lambda x: -log_post(x, m), PRIOR_MEAN[free_settings(m)], method="L-BFGS-B",
                 options={"maxiter": 80, "eps": 1e-4, "ftol": 1e-10})
    return r.x


def smooth(z, m):
    sh = m["nc"].shape
    s, v, g = np.zeros(sh), np.zeros(sh), np.zeros(sh)
    _filter(m["y"], m["nc"], m["h"], m["wc"], m["wp"], m["scale"], natural(full(z, m)), True, s, v, g)
    return s, np.maximum(v, 0), g


def national_path(d, anchor, year_end, provisional=None):
    """UK total and each nation's share, monthly, with a spread for each. Uses migration as published at the time.
    `provisional` = (year, people): ONS's provisional UK mid-year total, when one was out by December."""
    o = d["official"]
    T = month(year_end, 12)
    uk = lambda c, y: float(o[f"{c}_{y}"].sum())
    lt = d["ltim"][d["ltim"].published == year_end].set_index("year_to_june").net
    dm = d["deaths"].groupby(["year", "month"]).deaths.sum()
    tot, sd = np.zeros(T + 1), np.zeros(T + 1)
    tot[0] = uk("population", Y0)
    for y in range(Y0 + 1, year_end + 2):
        t0 = month(y - 1, 6)
        if y <= anchor:
            gain = uk("population", y) - uk("population", y - 1)
            nat, extra = uk("births", y) - uk("deaths", y), 0.0
        else:
            q = min(y, 2025)  # births and deaths are registered counts, taken as known up to June `year_end`
            q = q if y <= year_end else min(year_end, 2025)
            nat = uk("births", q) - uk("deaths", q)
            a = uk("population", anchor) - uk("population", anchor - 1) - uk("births", anchor) + uk("deaths", anchor)
            in_table = min(y, year_end) in lt.index
            net = float(lt[min(y, year_end)]) if in_table else a
            gain = nat + net
            # First-published migration has since moved by about 145,000 on average (root mean square, 2022-2025).
            extra = 145e3 if in_table else 200e3
            if provisional and y == provisional[0]:
                gain, extra = provisional[1] - tot[t0], 60e3
        rel = np.ones(12) / 12
        if all((y - (m > 6), m) in dm.index for m in range(1, 13)):
            mo = np.array([dm[(y - (m > 6), m)] for m in (7, 8, 9, 10, 11, 12, 1, 2, 3, 4, 5, 6)], float)
            rel = mo / mo.sum()
        q = min(y, year_end, 2025)
        births, deaths = uk("births", q), uk("deaths", q)
        rest = gain - births + deaths
        step = births / 12 - deaths * rel + rest / 12
        for k in range(12):
            t = t0 + k + 1
            if t <= T:
                tot[t] = tot[t0] + step[: k + 1].sum()
                sd[t] = np.sqrt(sd[t0] ** 2 + (extra * (k + 1) / 12) ** 2)
    nations = ["E", "N", "S", "W"]
    yr = np.arange(Y0, anchor + 1)
    sh = np.array([[o.loc[o.nation == n, f"population_{y}"].sum() for n in nations] for y in yr], float)
    ls = np.log(sh / sh.sum(1, keepdims=True))
    ch = np.diff(ls, axis=0)
    drift = 0.7 * ch[-2:].mean(0)
    err = np.sqrt(np.mean((ch[2:] - 0.7 * (ch[1:-1] + ch[:-2]) / 2) ** 2, 0))
    lsh, ssh = np.zeros((4, T + 1)), np.zeros((4, T + 1))
    for t in range(T + 1):
        k = t / 12
        if k <= anchor - Y0:
            lsh[:, t] = [np.interp(k, yr - Y0, ls[:, j]) for j in range(4)]
        else:
            f = k - (anchor - Y0)
            lsh[:, t], ssh[:, t] = ls[-1] + drift * f, err * f
    lsh -= np.log(np.exp(lsh).sum(0))
    return tot, sd, dict(zip(nations, lsh)), dict(zip(nations, ssh))


def combine(m, s, v, nat):
    """People by area and month, and the spread of the log. Shares are scaled to add up to the national account."""
    tot, sd, lsh, ssh = nat
    pop, var = np.zeros_like(s), np.zeros_like(s)
    for n in np.unique(m["nation"]):
        k = m["nation"] == n
        e = np.exp(s[k])
        pop[k] = tot * np.exp(lsh[n]) * e / e.sum(0)
        var[k] = v[k] + (sd / tot) ** 2 + ssh[n] ** 2
    return pop, np.sqrt(var)


def simple(d, anchor, target):
    """Simple rivals: frozen; own average growth over three years; every area grows at the national rate."""
    o = d["official"]
    last = o[f"population_{anchor}"].astype(float).values
    h = target - anchor
    trend = last * (last / o[f"population_{anchor - 3}"].values) ** (h / 3)
    tot = national_path(d, anchor, target)[0]
    return {"frozen": last, "own trend": trend, "national growth": last * tot[month(target, 6)] / last.sum()}


def curvature(z, m, e=0.02):
    """Laplace approximation: inverse of minus the second derivatives of the log posterior at its mode."""
    k = len(z)
    E = np.eye(k) * e
    H = np.zeros((k, k))
    for i in range(k):
        for j in range(i, k):
            H[i, j] = H[j, i] = -(log_post(z + E[i] + E[j], m) - log_post(z + E[i] - E[j], m)
                                  - log_post(z - E[i] + E[j], m) + log_post(z - E[i] - E[j], m)
                                  ) / (4 * E[i, i] * E[j, j])
    w, V = np.linalg.eigh(H)
    return (V / np.maximum(w, 1.0)) @ V.T


def sample(m, z0, draws=5000, warm=3000, seed=0):
    """One adaptive random-walk Metropolis chain over the global settings (hidden values integrated out)."""
    rng = np.random.default_rng(seed)
    k = len(z0)
    cov = curvature(z0, m)
    z = z0 + 2 * np.linalg.cholesky(cov) @ rng.normal(size=k)  # start chains apart
    lp = log_post(z, m)
    mean, step = z0.copy(), 2.38 ** 2 / k
    out = np.zeros((draws, k))
    chol, scale = np.linalg.cholesky(cov), 1.0
    for i in range(warm + draws):
        q = z + scale * np.sqrt(step) * chol @ rng.normal(size=k)
        lq = log_post(q, m)
        acc = np.log(rng.random()) < lq - lp
        if acc:
            z, lp = q, lq
        if i < warm:
            w = 1 / (i + 10) ** 0.7
            dz = z - mean
            mean = mean + w * dz
            cov = (1 - w) * cov + w * np.outer(dz, dz)
            scale = np.exp(np.log(scale) + w * (acc - 0.25))
            if i % 25 == 0:
                chol = np.linalg.cholesky(cov + 1e-10 * np.eye(k))
        else:
            out[i - warm] = z
    return out


def health(chains):
    """Split R-hat and effective sample size for each setting. chains: (chain, draw, setting)."""
    c, n, k = chains.shape
    x = chains.reshape(c * 2, n // 2, k)
    w = x.var(1, ddof=1).mean(0)
    b = x.mean(1).var(0, ddof=1) * (n // 2)
    vp = (n // 2 - 1) / (n // 2) * w + b / (n // 2)
    rhat = np.sqrt(vp / w)
    ess = np.zeros(k)
    for j in range(k):
        y = x[:, :, j] - x[:, :, j].mean(1, keepdims=True)
        f = np.fft.rfft(y, 2 * y.shape[1])
        ac = np.fft.irfft(f * np.conj(f))[:, : y.shape[1]].mean(0) / y.shape[1]
        rho = 1 - (w[j] - ac) / vp[j]
        pairs = rho[: len(rho) // 2 * 2].reshape(-1, 2).sum(1)
        stop = np.argmax(pairs < 0) if (pairs < 0).any() else len(pairs)
        ess[j] = x.shape[0] * x.shape[1] / max(2 * pairs[:stop].sum() - 1, 1e-9)
    return rhat, np.minimum(ess, c * n)
