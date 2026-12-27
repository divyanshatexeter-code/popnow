# popnow: how many people live here this month?

popnow estimates the number of people living in each small area of England **every month**, with an honest range, using only public data. Official small-area figures come out once a year, for 30 June, and are published many months after that date. popnow fills the gap and checks itself against those official figures.

It is an open, reproducible build of a population-estimation method I designed during my MBA consultancy project for a UK water company (2026). That project used confidential company records and the model was designed, not built. **This repository builds and tests it on public data only (ONS, VOA, MHCLG, NHS England). It contains no company data, code or figures.**

Pilot areas: **Test Valley** in Hampshire (81 small areas, about 134,000 people in households), where many new homes are built, and **Brighton and Hove** (165 small areas, about 276,000 people in households), a city of flats and students where few are built.

## Results in one minute

Tested on 2016 to 2025: each year the model only sees data available at the time, predicts the next year, and is scored against the ONS estimate published later. Error is the average gap per small area, one year ahead.

| | Test Valley | Brighton and Hove |
|---|---|---|
| A figure frozen at last year's estimate | 2.30% | **1.91%** |
| Best simple method | 2.06% (each area's own trend) | 1.91% (frozen figure) |
| **popnow v1.1 (adds new homes)** | **1.68%** | 1.90% |
| v1.1 + GP registrations (candidate, see below) | 1.46% | 1.67% |
| v1.1 passes the pass/fail tests set before fitting | 11 of 11 | 9 of 11 |

Source: `outputs/v1/` and `outputs/v1_brighton_hove/` (`backtest_scores.csv`, `summary.json`, `gp_summary.json`), run 14 Dec 2026. Pass/fail rules: [docs/specification.md](docs/specification.md).

**What this shows:**
1. **Where homes are built, new-home records make the estimate better.** In Test Valley's 19 fastest-growing areas, one-year error falls from 4.0% (best simple method) to 3.0%, and the 90% ranges contain the true figure 93% of the time.
2. **Where little is built, they add nothing.** In Brighton and Hove a frozen figure is as good as v1. I report that as a result, not a failure to hide: the extra layer has to earn its place area by area.
3. **GP registrations are the strongest timely signal found so far,** but they cannot be trusted yet (see "What does not work yet").

![Back-test error by method](outputs/v1/fig_v1_backtest.png)

## UK-wide version (new, experimental)

A simpler, faster model now covers **all 46,844 small areas in England, Wales, Scotland and Northern Ireland**. It uses past growth, new homes (England and Wales) and GP registrations (England). One year ahead its average error in England is 1.45%, against 1.87% for a frozen figure; part of that gain is flattered, because ONS uses GP data too. Northern Ireland has too short a history, so it keeps the last official figure. It passes 21 of 25 checks. Results and limits: [docs/uk_model.md](docs/uk_model.md).

Re-run month by month since 2021, it fell behind the fast growth of 2022 to 2023 and then caught up: [docs/hindcast.md](docs/hindcast.md).

## Why it matters

Water companies, energy networks, councils and NHS planners need to know how many people live in an area *now*. For a water company, population is the bottom half of per capita consumption: if the population figure is too low, each person appears to use too much water. A figure frozen at one year's estimate drifts fast in growing areas. Frozen at 2011, Test Valley's figure would by mid-2025 be **19,000 people (16.3%) below** the ONS estimate, and 25 of its 81 small areas would be more than 10% out (`outputs/frozen_since_2011.csv`).

![Published population minus a figure frozen at 2011](outputs/fig1_frozen_gap.png)

## How it works, in plain English

Each month, for each small area (an LSOA, typically 1,000 to 3,000 people):

> people living in homes this month = last month's figure, plus the area's background trend, plus residents of homes finished recently, plus a range for what the model cannot know

- **Start point:** the latest ONS small-area estimate (30 June 2025). People in care homes, halls and other communal establishments are kept separate, at their Census 2021 count.
- **New homes:** when each new home was finished comes from energy performance certificates for new dwellings (MHCLG, by month). How many were built comes from council tax records by build year (VOA). The model learns that a new home adds about 1.1 residents in its first year and keeps filling for several years, with a delay of about 3 months from certificate to residents counted (Test Valley, `docs/v1_results.md`).
- **Uncertainty:** a Bayesian model (PyMC) that shares information across areas but lets each area keep its own trend. Every figure comes with a 90% range, and the last 5 months are marked provisional.
- **Discipline:** the pass/fail thresholds were written down before the model was fitted, and every later change to them is logged in [docs/specification.md](docs/specification.md).

## What does not work yet

- **High-growth areas three years ahead.** v1 undercounts Test Valley's 19 fastest-growing areas by about 5% on average three years out (bias −5.4%, error 7.0%). That is far better than a frozen figure (15.1%) but still large (`outputs/v1/backtest_scores.csv`).
- **v1 is not yet the default model.** Version 1.1 (14 Dec 2026) fixed the starting assumptions that allowed implausibly fast growth, and narrowed the ranges. A later fix (same day) made the model's fitting settle reliably in both districts. One technical check still narrowly fails in each district: in 1 of 9 test years the ranges are slightly too wide on the data the model was fitted to. That check is kept strict. In Brighton and Hove v1.1 also fails 2 of 11 thresholds (high-growth areas and range width), and it beats a frozen figure only by a hair (1.90% against 1.91%).
- **GP registrations look better than they are.** ONS builds its own small-area estimates partly from GP registration data, so testing GP against ONS flatters it. And the NHS cleaned GP lists in 2026: in Brighton and Hove registrations fell by 2.7% in a year (323,900 in July 2025 to 315,200 in July 2026, NHS England Digital), which would wrongly show the city shrinking. Since v1.1 the clean-up is modelled as a one-off step tied to each area's 2025 over-count; this removes most of the false fall, but it can only be checked against the ONS mid-2026 figures due in 2027. A GP-adjusted estimate is produced as a candidate, not used in the headline figures ([docs/gp_layer.md](docs/gp_layer.md)).
- **New-build certificate data has a gap.** For Test Valley, the bulk download holds fewer new-build certificates since 2022 than MHCLG's own published counts (about half in 2026). Brighton and Hove does not show this. v1 takes counts from council tax records and only the timing from certificates, and the question is open with MHCLG ([docs/source_register.md](docs/source_register.md), section 3).
- **Students.** In Brighton and Hove, ONS estimates for areas with student halls swing by over 1,000 people between years. Holding communal residents at the Census count pushes those swings into the household figure.
- **Water resource zones** are approximated by whole small areas (Environment Agency boundaries, Test Valley only). They show the method, not figures for a water resources plan.
- **Inputs are refreshed by hand.** The model re-runs itself monthly, but new certificate and GP files still need downloading (some need a GOV.UK login).

## Current estimate (provisional)

| End of December 2026 | Household residents | 90% range | Plus communal (Census 2021) |
|---|---|---|---|
| Test Valley | about 134,700 | 133,700 to 135,800 | 1,632 |
| Brighton and Hove | about 277,600 | 276,400 to 278,900 | 8,500 |

Source: `outputs/v1/monthly_nowcast_district.csv` and `outputs/v1_brighton_hove/monthly_nowcast_district.csv`, run 14 Dec 2026. December has no new-home records yet, so it is filled from the previous 12 months. Brighton and Hove's figure comes from a model that fails some of its tests (above).

## Monthly shadow release

From January 2027 a GitHub Action re-runs both districts on the 3rd of each month and builds a **shadow release**: an experimental monthly estimate published alongside official figures so its record can be judged over time. Each release gives the data vintage, estimates by area and zone with ranges, the risks the ranges leave out, change since last month, comparison with ONS and with the previous release, data-quality flags, and a revisions log. See [docs/shadow_release.md](docs/shadow_release.md) and a [preview](docs/examples/shadow_release_preview_2026-12.md).

## Earlier finding (v0): property type helps, up to a point

Out of sample, ratios of people per home by property type cut the error from 7.0% (one district ratio) to 5.7%. But local occupancy still varies by about ±6.5% after allowing for housing mix, and 18 of 81 areas clearly differ from what their mix predicts. Terraced homes average more people than detached ones here (2.74 against 2.50) because new family estates in Test Valley are mostly terraced. **Property type and area are tangled together, so ratios borrowed from elsewhere can give false precision.** (`outputs/occupancy_ratios.csv`, `outputs/occupancy_cv.csv`.)

## Next steps

- Fix v1.1's last failing check (in-sample ranges) so it can become the default model.
- Check the modelled 2026 GP list clean-up against ONS mid-2026, then decide whether GP joins the default model.
- Run the shadow release for at least six months (January to June 2027) and publish its record against the mid-2026 ONS estimates when they appear.
- Build an address-weighted crosswalk from small areas to water resource zones.

## Run it

```
pip install -r requirements-lock.txt   # pinned versions, Python 3.13
python -m pytest -q                    # data checks, no look-ahead, totals add up
python run_all.py                      # v0, about 10 minutes on a laptop
python scripts/run_v1.py               # v1, Test Valley, about 15 minutes
python scripts/run_v1.py --district brighton_hove   # about 2.5 hours
python scripts/run_gp_layer.py --district test_valley   # GP layer on a finished run (seconds)
python scripts/v1_figures.py
python scripts/make_release.py --release 2027-01 --out releases/2027-01   # monthly release note
```

GitHub Actions runs the tests on every pull request and the full model plus the shadow release once a month ([docs/automation.md](docs/automation.md)). Full results: [docs/v1_results.md](docs/v1_results.md).

## Data sources (all public)

- ONS Census 2021 via Nomis: TS044 accommodation type (NM_2062_1), TS017 household size (NM_2037_1), TS001 residents by type (NM_2021_1)
- ONS small-area population estimates, 2021 LSOAs (NM_2014_1), mid-2011 to mid-2025
- MHCLG energy performance certificates for new dwellings, by LSOA and month, 2008 to November 2026 (`data/samples/`)
- VOA council tax stock of properties 2026, table CTSOP 4.1, by build year and LSOA (`data/raw/`)
- NHS England Digital, Patients Registered at a GP Practice, LSOA files, April and July 2016 to 2026 (`data/raw/`)
- Environment Agency water resource zone boundaries (Open Government Licence)
- Full list, with licences and known problems: [docs/source_register.md](docs/source_register.md)

## Author

Divyansh Saxena, One Planet MBA (University of Exeter), BEng Civil Engineering. MIT licence.
