import numpy as np
import pandas as pd

from src import gp_layer as gpl


def _gp():
    # parent published on 2011 boundaries until 2023, children from 2024
    g = pd.DataFrame({2022: [300.0, np.nan, np.nan, np.nan, 100.0],
                      2023: [330.0, np.nan, np.nan, np.nan, 110.0],
                      2024: [np.nan, 150.0, 100.0, 110.0, 121.0]},
                     index=["E01023199", "E01035450", "E01035451", "E01035452", "E01000001"])
    for p, cs in gpl.SPLITS.items():
        if p in g.index:
            g.loc[p] = g.loc[p].fillna(g.reindex(cs).sum(min_count=len(cs)))
    return g


def test_ratio_plain_lsoa():
    assert np.isclose(gpl.gp_ratio(_gp(), "E01000001", 2022, 2024), 1.21)


def test_ratio_child_falls_back_to_parent_when_child_missing():
    g = _gp()
    assert np.isclose(gpl.gp_ratio(g, "E01035450", 2022, 2023), 1.1)
    # parent total in 2024 is the sum of its children (360)
    assert np.isclose(gpl.gp_ratio(g, "E01035451", 2023, 2024), 360 / 330)


def test_ratio_missing_is_nan():
    assert np.isnan(gpl.gp_ratio(_gp(), "E01999999", 2022, 2023))


def test_combine_uses_only_earlier_targets():
    rows = []
    for o in (2016, 2017, 2018):
        for c in ("a", "b"):
            # GP is perfect, base is 10% high
            rows.append(dict(code=c, origin=o, horizon=1, actual=100.0, v1=110.0,
                             v1_lo90=100.0, v1_hi90=120.0, gp_ratio=100.0, group="established"))
    out = gpl.combine(pd.DataFrame(rows))
    w = out.groupby("origin").w_gp.first()
    assert w[2016] == 0.0          # no earlier target known at the first origin
    assert w[2017] == 1.0          # learned from the 2016 origin (target 2017 <= 2017)
    assert np.allclose(out.loc[out.origin == 2018, "v1_gp"], 100.0)
    # interval moves with the central estimate
    assert np.allclose(out.loc[out.origin == 2018, "v1_gp_lo90"], 90.0)


def test_repository_gp_file_covers_both_districts():
    g = gpl.load_gp(month=7)
    assert {2016, 2026} <= set(g.columns)
    tv = pd.read_csv("data/raw/test_valley_lsoa.csv").code
    bh = pd.read_csv("data/raw/brighton_hove_lsoa.csv").code
    for c in list(tv) + list(bh):
        assert np.isfinite(gpl.gp_ratio(g, c, 2016, 2026)), c


def test_cleaning_step_recovers_known_k():
    codes = [f"E0100{i:04d}" for i in range(40)]
    rng = np.random.default_rng(1)
    excess = pd.Series(np.linspace(0, 0.3, 40), index=codes)
    ons = pd.DataFrame({y: 1000.0 for y in range(2020, 2027)}, index=codes)
    gp = pd.DataFrame(index=codes, columns=range(2020, 2027), dtype=float)
    for y in range(2020, 2027):
        gp[y] = ons[y] / (1 - excess) * (1 + 0.002 * rng.standard_normal(40))
    gp[2026] = gp[2026] * (1 - 0.1 * excess)  # cleaning removes 10% of the over-count
    k, ex = gpl.list_cleaning_step(gp, ons, codes)
    assert abs(k - 0.1) < 0.02
    fixed = gpl.correct_for_cleaning(gp, k, ex)
    assert np.allclose(fixed[2026] / gp[2025], 1, atol=0.01)
