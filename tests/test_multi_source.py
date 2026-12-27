import numpy as np
import pytest

from src import multi_source as ms


@pytest.fixture(scope="module")
def d():
    return ms.load()


def test_month_numbering():
    assert ms.label(0) == "2011-06" and ms.label(ms.month(2026, 12)) == "2026-12" and ms.label(ms.month(2025, 1)) == "2025-01"


def test_every_authority_has_each_source(d):
    o = d["official"]
    assert len(o) == 361
    assert set(d["payroll"].la) == set(o.la)
    assert set(d["gp"].la) == set(o[o.nation == "E"].la)
    assert set(d["deaths"].la) == set(o[o.nation.isin(["E", "W"])].la)


def test_monthly_deaths_agree_with_official_components(d):
    q = d["deaths"]
    a = q[((q.year == 2023) & (q.month > 6)) | ((q.year == 2024) & (q.month <= 6))].groupby("la").deaths.sum()
    b = d["official"].set_index("la").deaths_2024.reindex(a.index)
    assert abs(a.sum() / b.sum() - 1) < 0.02 and (abs(a / b - 1) < 0.1).all()


def test_no_later_data_reaches_a_past_estimate(d):
    """Change everything dated after December 2022; the estimate made then must not move."""
    import copy
    e = copy.deepcopy(d)
    for k, c in (("gp", "patients"), ("payroll", "jobs"), ("deaths", "deaths")):
        e[k].loc[e[k].year > 2022, c] *= 3
    for y in (2022, 2023, 2024, 2025):
        e["official"][f"population_{y}"] *= 2
    e["ltim"].loc[e["ltim"].published > 2022, "net"] = 0
    out = []
    for q in (d, e):
        m = ms.prepare(q, 2021, 2022, ("gp", "payroll"))
        x = ms.PRIOR_MEAN[ms.free_settings(m)]
        s, v, _ = ms.smooth(x, m)
        out.append(ms.combine(m, s, v, ms.national_path(q, 2021, 2022))[0][:, ms.month(2022, 6)])
    assert np.allclose(out[0], out[1], rtol=1e-9)


def test_filter_matches_direct_gaussian_smoothing():
    """Smoothed mean and variance against brute-force conditioning of the joint normal distribution."""
    rng = np.random.default_rng(1)
    T = 8
    m = {"y": np.full((1, T, 3), np.nan), "nc": rng.normal(0, 1e-3, (1, T)), "h": np.zeros((1, T)),
         "wc": np.ones(T), "wp": np.ones(T), "scale": np.array([1.3])}
    m["y"][0, [0, 6], 0] = [-5.0, -4.99]
    m["y"][0, 2:, 1] = -5 + rng.normal(0, 0.01, T - 2)
    m["y"][0, 1:, 2] = -5 + rng.normal(0, 0.01, T - 1)
    x = ms.PRIOR_MEAN[ms.free_settings(m)]
    s, v, g = ms.smooth(x, m)
    qs, qg, qc, qp, r0, r1, r2, phi, kap, beta, lam = ms.natural(ms.full(x, m))
    k = ms.NS
    A = np.array([[1, 1, 0, 0, 0], [0, phi, 0, 0, 0], [kap, kap, 1 - kap, 0, 0], [0, 0, 0, 1, 0], [0, 0, 0, 0, 1.0]])
    P0 = np.diag([r0**2, 1e-6, r0**2, .25, .25]); P0[0, 2] = P0[2, 0] = r0**2
    B = np.array([1, 0, kap, 0, 0.0])
    Q = np.outer(B, B) * (qs * 1.3) ** 2 + np.diag([0, (qg * 1.3) ** 2, 0, qc**2, qp**2])
    mu, V = [np.array([-5.0, 0, -5.0, 0, (1 - lam) * -5.0])], [P0]
    for t in range(1, T):
        mu.append(A @ mu[-1] + B * m["nc"][0, t]); V.append(A @ V[-1] @ A.T + Q)
    C = np.zeros((T * k, T * k))
    for a in range(T):
        for b in range(a, T):
            c = np.linalg.matrix_power(A, b - a) @ V[a]
            C[b*k:b*k+k, a*k:a*k+k] = c; C[a*k:a*k+k, b*k:b*k+k] = c.T
    Z = [np.array([1, 0, 0, 0, 0.0]), np.array([0, 0, 1, 1, 0.0]), np.array([lam, 0, 0, 0, 1.0])]
    H, obs, R = [], [], []
    for t in range(1, T):
        for j in range(3):
            if np.isfinite(m["y"][0, t, j]):
                h = np.zeros(T * k); h[t*k:t*k+k] = Z[j]
                H.append(h); obs.append(m["y"][0, t, j]); R.append([r0, r1, r2][j] ** 2)
    H, mu = np.array(H), np.concatenate(mu)
    G = C @ H.T @ np.linalg.inv(H @ C @ H.T + np.diag(R))
    mean, var = mu + G @ (np.array(obs) - H @ mu), np.diag(C - G @ H @ C)
    assert np.allclose(s[0], mean[::k], atol=1e-7)
    assert np.allclose(g[0], mean[1::k], atol=1e-7)
    assert np.allclose(v[0], var[::k], rtol=1e-4, atol=1e-11)


def test_areas_add_up_to_the_national_total(d):
    m = ms.prepare(d, 2024, 2025, ("gp", "payroll"))
    s, v, _ = ms.smooth(ms.PRIOR_MEAN[ms.free_settings(m)], m)
    nat = ms.national_path(d, 2024, 2025)
    pop, sd = ms.combine(m, s, v, nat)
    assert np.allclose(pop.sum(0), nat[0])
    assert (sd[:, -1] > 0).all() and (sd[:, -1] > sd[:, ms.month(2024, 6)]).all()
