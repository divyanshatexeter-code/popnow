import numpy as np
import pandas as pd
import pytest

from src import uk_model as uk


@pytest.fixture(scope="module")
def pilots():
    out = []
    for name in ("test_valley", "brighton_hove"):
        d = pd.read_csv(f"data/raw/{name}_lsoa.csv").set_index("code")
        x = d[[c for c in d if c.startswith("mye")]].rename(columns=lambda c: int(c[3:]))
        out.append(x.rename_axis(columns="year").stack().rename("pop").reset_index()
                   .assign(nation="England", district=name))
    return uk.to_wide(pd.concat(out))


def test_no_look_ahead(pilots):
    P, info = pilots
    Q = P.copy()
    Q.loc[:, [y for y in Q.columns if y > 2019]] *= 3
    a, da = uk.forecast(P, info, 2019, 1)
    b, db = uk.forecast(Q, info, 2019, 1)
    pd.testing.assert_frame_equal(a, b)
    pd.testing.assert_frame_equal(da, db)


def test_districts_equal_sum_of_areas(pilots):
    P, info = pilots
    A, D = uk.nowcast(P, info, "2026-12")
    pd.testing.assert_series_equal(A.groupby("district").pred.sum(), D.pred.sort_index(), check_names=False)
    assert ((A.lo90 <= A.pred) & (A.pred <= A.hi90)).all()


def test_short_history_keeps_last_figure(pilots):
    P, info = pilots
    P, info = P.copy(), info.copy()
    ni = info.index[:20]
    info.loc[ni, ["nation", "district"]] = ["Northern Ireland", "NI"]
    P.loc[ni, [y for y in P.columns if y < 2021]] = np.nan
    est, dist = uk.forecast(P, info, 2024, 1)
    np.testing.assert_allclose(est.pred[ni], P.loc[ni, 2024])
    assert (est.hi90[ni] > est.lo90[ni]).all()
    assert dist[["lo90", "hi90"]].notna().all().all()
    assert dist.loc["NI", "last_figure"] and not dist.loc["brighton_hove", "last_figure"]


def test_duplicate_rows_rejected():
    d = pd.DataFrame({"code": ["a", "a"], "year": [2020, 2020], "pop": [1, 2], "nation": "x", "district": "y"})
    with pytest.raises(ValueError):
        uk.to_wide(d)


def test_signals_use_only_past_releases():
    from scripts.run_uk import load
    from src import uk_signals as us
    P, info = load()
    homes = us.homes_signal(P)
    V = pd.read_csv("data/uk/voa_new_homes_lsoa_2026.csv.gz", index_col=0)
    code = info.index[info.nation == "Wales"][0]
    # forecast 2022 -> 2024 seen in June 2024: latest build year published is 2022
    assert homes(2022, 2, 0).homes_a[code] == V.bp_2022[code] / P[2022][code]
    assert homes(2022, 2, 1).homes_a[code] == V.bp_2021[code] / P[2022][code]
    own, common, group = us.load_gp(P, info)
    base = us.gp_signal(P, info, (own, common, group))(2022, 2, 1)
    later = common.copy()
    later[2024] *= 2
    pd.testing.assert_frame_equal(base, us.gp_signal(P, info, (own, later, group))(2022, 2, 1))
    assert base.gp[info.index[info.nation == "England"]].notna().all()


def test_few_years_give_wider_district_ranges():
    e = [pd.Series([0.01, 0.02, 0.0]), pd.Series([-0.02, -0.01, 0.0])]
    assert uk.district_half_width(e) > uk.district_half_width(e * 4)
