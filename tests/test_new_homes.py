"""Data and look-ahead checks for the new-homes layer (specification H6, H7)."""
import numpy as np
import pandas as pd
import pytest

from src import new_homes as nh
from src import v1_model as v1


@pytest.fixture(scope="module")
def truth():
    return v1.load_truth()


def test_truth_is_household_residents(truth):
    H, mye, info = truth
    assert len(H) == 81
    # spec 2.1 (a): ONS estimate minus Census 2021 communal residents
    assert np.allclose(mye.sub(H, axis=0).values, info.communal.values[:, None])
    assert info.communal.sum() == 1632
    assert (info.group == "high_growth").sum() == 19


def test_voa_publication_rule():
    # the 31 March 2026 release came out on 24 Sep 2026, holding build years to 2025
    assert nh.voa_last_complete_year("2026-12") == 2025
    assert nh.voa_last_complete_year("2026-06") == 2024
    assert nh.voa_last_complete_year("2020-06") == 2018


@pytest.mark.parametrize("year", [2017, 2021, 2025])
def test_no_look_ahead(truth, year):
    """H7: nothing dated after the decision date is read."""
    H, _, _ = truth
    dd = v1.decision_date(year)
    homes = nh.build(H.index, dd)
    assert homes.months.max() <= dd
    assert homes.epc_last_month <= dd
    assert homes.voa_last_year == year - 2
    # training uses ONS estimates up to the origin only
    _, t_arr, _, _, e_idx = v1.training_arrays(H, homes, year - 1)
    assert t_arr.max() == year - 1
    assert e_idx.max() <= homes.month_index(dd)


def test_voa_level_matches_voa_counts(truth):
    """For published build years, monthly LSOA series add up to VOA's counts."""
    H, _, _ = truth
    homes = nh.build(H.index, "2026-12")
    lsoa, _, _ = nh.load_voa()
    M = pd.DataFrame(homes.values, index=H.index, columns=homes.months)
    for y in (2015, 2020, 2025):
        got = M.loc[:, [m for m in homes.months if m.year == y]].sum(axis=1)
        assert np.allclose(got.values, lsoa[y].reindex(H.index).fillna(0).values)


def test_raw_mode_keeps_epc_counts(truth):
    H, _, _ = truth
    homes = nh.build(H.index, "2026-12", mode="raw_epc")
    E = nh.load_epc(H.index)
    assert np.isclose(homes.values.sum(), E.values.sum())


def test_window_sum_interpolates(truth):
    H, _, _ = truth
    homes = nh.build(H.index, "2026-12")
    a = homes.window_sum("2019-06", "2020-06", 0)
    b = homes.window_sum("2019-06", "2020-06", 1)
    half = homes.window_sum("2019-06", "2020-06", 0.5)
    assert np.allclose(half, (a + b) / 2)


def test_voa_only_mode_spreads_build_years_evenly():
    """Fallback for districts without an EPC extract (Brighton and Hove for now)."""
    H, _, _ = v1.load_truth("data/raw/brighton_hove_lsoa.csv")
    assert len(H) == 165
    homes = nh.build(H.index, "2026-12", mode="voa_only", fill_to="2026-12", district="E06000043",
                     voa_path="data/raw/voa_ctsop4_1_build_year_brightonhove_2026-03-31.csv")
    lsoa, _, _ = nh.load_voa("data/raw/voa_ctsop4_1_build_year_brightonhove_2026-03-31.csv", "E06000043")
    M = pd.DataFrame(homes.values, index=H.index, columns=homes.months)
    got = M.loc[:, [m for m in homes.months if m.year == 2024]].sum(axis=1)
    assert np.allclose(got.values, lsoa[2024].reindex(H.index).values)
    assert homes.voa_last_year == 2025
    # 2026 is not yet published as a full year: filled with the 2024-2025 average
    jan26 = M[pd.Period("2026-01", "M")]
    assert np.allclose(jan26.values, lsoa[[2024, 2025]].mean(axis=1).reindex(H.index).values / 12)
