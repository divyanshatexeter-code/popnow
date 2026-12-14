"""Model plumbing checks that run in seconds (no MCMC)."""
import numpy as np
import pandas as pd

from src import new_homes as nh
from src import v1_model as v1


def fake_post(n, S=50, beta=2.0, gamma=0.0, delay=0.0, r=0.0, s=1e-9, omega=1e-9):
    return dict(beta=np.full(S, beta), gamma=np.full(S, gamma), delay_months=np.full(S, delay),
                r=np.full((n, S), r), s=np.full((n, S), s), omega=np.full(S, omega))


def test_simulation_adds_residents_per_new_home():
    H, _, _ = v1.load_truth()
    homes = nh.build(H.index, "2026-12")
    post = fake_post(len(H), beta=2.0)
    sims = v1.simulate_years(H[2020].values, homes, 2020, 2021, post, np.random.default_rng(0))
    added = homes.window_sum("2020-06", "2021-06", 0) * 2.0
    assert np.allclose(sims[:, 0], H[2020].values + added, rtol=1e-6)


def test_monthly_totals_reconcile():
    """H6: district = sum of LSOAs in every draw; months labelled as the spec says."""
    H, _, _ = v1.load_truth()
    homes = nh.build(H.index, "2026-12", fill_to="2026-12")
    post = fake_post(len(H), s=0.01, omega=0.2)
    monthly, level = v1.monthly_nowcast(H, homes, post, 2025, "2026-12", np.random.default_rng(1))
    assert np.isclose(monthly.household_median.iloc[-1], np.median(level.sum(0)))
    # central estimates (means) add up exactly from LSOA to district
    assert np.isclose(monthly.household_central.iloc[-1], level.mean(1).sum())
    assert monthly.status.iloc[0] == "anchored"
    assert (monthly.status.iloc[-5:] == "provisional").all()
    assert (monthly.status.iloc[1:-5] == "estimated").all()
    assert len(monthly) == 19  # June 2025 to December 2026


def test_monthly_matches_annual_without_noise():
    """With no noise, 12 monthly steps land close to one annual step."""
    H, _, _ = v1.load_truth()
    homes = nh.build(H.index, "2026-12", fill_to="2026-12")
    post = fake_post(len(H), beta=1.5, gamma=0.1, delay=3.0, r=-0.002)
    annual = v1.simulate_years(H[2024].values, homes, 2024, 2025, post, np.random.default_rng(0))[:, 0]
    H2 = H.copy()
    _, level = v1.monthly_nowcast(H2, homes, post, 2024, "2025-06", np.random.default_rng(0))
    assert np.allclose(level[:, 0], annual, rtol=0.01)


def test_delay_draws_follow_weights():
    """With the delay summed out, posterior_draws picks one delay per draw from its weights."""
    import types
    import xarray as xr
    from src import v1_model as m
    C, D, n, Y = 2, 500, 3, 2
    w = np.zeros((C, D, len(m.DELAY_GRID)))
    w[..., 4] = 0.75
    w[..., 9] = 0.25
    sc = lambda *s: np.ones((C, D) + s)
    post = xr.Dataset({
        "beta": (("chain", "draw"), sc()), "gamma": (("chain", "draw"), sc()),
        "omega": (("chain", "draw"), sc()), "tau_t": (("chain", "draw"), sc()),
        "r": (("chain", "draw", "n"), sc(n)), "s": (("chain", "draw", "n"), sc(n)),
        "eta": (("chain", "draw", "y"), sc(Y)),
        "delay_weights": (("chain", "draw", "k"), w)})
    out = m.posterior_draws(types.SimpleNamespace(posterior=post))
    d = out["delay_months"]
    assert set(np.unique(d)) <= {4.0, 9.0}
    assert abs((d == 4).mean() - 0.75) < 0.05
    assert abs(m.DELAY_PRIOR.sum() - 1) < 1e-12
