# popnow – small-area population nowcasting on public data

An open, reproducible test of the population-estimation approach I designed during my MBA consultancy for a UK water company (2026). That project worked with confidential company records. **This repository uses only public data (ONS, VOA, MHCLG) and contains no company data.**

Test area: **Test Valley, Hampshire – all 81 small areas (LSOAs), 54,713 households, 128,862 household residents (Census 2021).**

## The problem
Water companies, energy networks and councils need to know how many people live in an area *now*. Official figures are refreshed once a year at best and lag behind new housing. If the population figure is too low, per-capita consumption reads too high.

## What this repository does
| Step | Question | Public data |
|---|---|---|
| 1. People per home (`src/occupancy_model.py`) | Does property-type detail improve a population estimate, or does it create false precision? | Census 2021 TS044 (households by accommodation type), TS001 (household residents) |
| 2. Back-test (`src/nowcast_backtest.py`) | Does a dynamic, uncertainty-aware estimate beat a frozen figure, and are its intervals honest? | ONS small-area population estimates, mid-2011 to mid-2025 |
| 3. Monthly nowcast | What is the population likely to be in December 2026, with a range? | Same |

Methods: hierarchical Bayesian models in PyMC (partial pooling across small areas), 10-fold cross-validation, rolling-origin back-test with no future data, 90% interval coverage checks.

## v1: adding new homes (14 Dec 2026)
v1 adds the missing evidence: **when new homes are finished** (energy performance certificates for new dwellings, by month) and **how many** (Valuation Office Agency council tax records, by build year). A new home is assumed to add residents after a short delay, and estates keep filling up for a few years after they are built. Full write-up: [docs/v1_results.md](docs/v1_results.md).

| 1 year ahead, 2016–2025 | All 81 areas | Established (62) | High-growth (19) |
|---|---|---|---|
| Best v0 method (own trend) | 2.06% | 1.45% | 4.03% |
| **v1 with new homes** | **1.69%** | **1.29%** | **2.99%** |

- v1 passes all 11 pass/fail thresholds set in advance in [docs/specification.md](docs/specification.md). Its 90% ranges contain the truth 93% of the time and are much narrower than v0's (median width 6.9% against 9.5%).
- What it does not do well: three years ahead it still undercounts the high-growth areas by about 5%. It does not beat the simple trend in every year (it loses in 3 of 9 years in high-growth areas, worst around the 2021 Census). Two technical model checks failed narrowly. Version 1.1 (14 Dec 2026) fixes one of them and narrows the ranges (median width 6.4%, error 1.68%), but its ranges are still slightly too wide on the data it was fitted to in 2 of 9 years, so **v1 is still a candidate, not the default model**.
- The new-build certificate data released since 2022 holds 20–40% fewer homes than the council tax records. v1 takes the count from council tax records and only the timing from certificates.

**Second district, Brighton and Hove (a city of flats and students):** here a frozen figure is as good as any method (1.91% error against v1's 1.92%), because little is built. Even with monthly new-build records, v1 fails 3 of the 11 thresholds and its sampler does not settle. That is a useful negative result: the new-homes layer earns its place where homes are built, not everywhere. Details in [docs/v1_results.md](docs/v1_results.md#7b-brighton-and-hove-rerun-with-epc-timing-14-dec-2026-later-the-same-day).

**GP registrations (candidate layer):** the change in GP registrations between quarterly releases is the strongest single signal found so far. Blended with v1, one-year error falls to **1.46%** in Test Valley and **1.67%** in Brighton and Hove (10 of 11 thresholds pass there). It is not the default yet, for two reasons. ONS builds its own small-area estimates partly from GP data, so this test flatters it. And the NHS cleaned GP lists in 2026, which would wrongly show Brighton shrinking by about 2.7%. Since v1.1 that clean-up is modelled as a one-off step, which removes most of the false fall, but it can only be checked against ONS figures for mid-2026, due in 2027. Details in [docs/gp_layer.md](docs/gp_layer.md).

![Back-test error by method](outputs/v1/fig_v1_backtest.png)

**Monthly estimate, December 2026 (provisional):** about **134,700 people living in households** (90% range 133,600–135,900), see `outputs/v1/monthly_nowcast_district.csv`. These figures are for people living in households; people in care homes and other communal establishments (1,632 at the 2021 Census) are added separately.

## Results of v0 (run 12 Dec 2026)
**A frozen figure drifts badly.** A figure frozen at 2011 would by mid-2025 be **19,000 people (16.3%) below** the published estimate for Test Valley. **25 of 81** small areas would be more than 10% out.

![Published population minus a figure frozen at 2011](outputs/fig1_frozen_gap.png)

**Property type helps, but only up to a point.** Out of sample, property-type ratios cut the error from **7.0% (one district ratio) to 5.7%**, and their 90% intervals contain the truth **86%** of the time. After allowing for housing mix, local occupancy still varies by about **±6.5%**, and **18 of 81** areas clearly differ from what their housing mix predicts. New estates run up to +12% higher and older town-centre areas up to −18% lower. Fitted ratios: detached 2.50, semi 2.36, terraced 2.74, flats 1.38. Terraced reads above detached here because new family estates in Test Valley are heavily terraced. **Property type and area are confounded, so borrowed type ratios can mislead.**

**Back-test (2016–2025, 81 areas, 1 year ahead), mean absolute % error:**
| Method | Error | Notes |
|---|---|---|
| Frozen figure | 2.28% | |
| District growth applied everywhere | 2.49% | worse than doing nothing |
| Each area's own trend | **2.03%** | best point estimate |
| Hierarchical Bayesian growth | 2.27% | 90% intervals contain the truth **95.6%** of the time |

![Back-test error by method](outputs/fig2_backtest.png)

The honest reading: in established areas every method is within about 1.5%. **Most of the error sits in the 19 high-growth areas** (population up more than 10% between 2011 and 2021), where the frozen figure is out by 5.4% after one year. Pooling growth across areas does not fix that. What fixes it is evidence about new homes – the "population flows" layer that this public data set does not contain.

**Monthly nowcast, December 2026 (provisional):** about **135,900 people** (90% range 134,100–137,900), rolled forward from the mid-2025 estimate.

## What it shows about the approach
1. A single frozen number hides large local errors. Report a range, flag recent months as provisional, and revise.
2. Local detail must earn its place. Type ratios borrowed from elsewhere can create false precision.
3. Growth comes from new housing. The next data layer has to be housing completions, new connections or GP registrations, not more statistical smoothing.

## Next steps
- ~~Add a new-homes layer~~ Done in v1 (EPC timing, VOA counts).
- Fix the last model check (in-sample ranges, H5) that v1.1 narrowly fails, then make v1 the default.
- Add NHS GP registrations by LSOA (published quarterly at this level) as a timely population signal, with its known over-count modelled.
- Add a spatial crosswalk from LSOAs to water resource zones (address-weighted) and carry the allocation uncertainty forward.
- Run a second contrasting district (urban or coastal).

## Run it
```
pip install -r requirements-lock.txt   # pinned versions, Python 3.13
python -m pytest -q                    # data checks, no look-ahead, totals add up
python run_all.py                      # v0, about 10 minutes on a laptop
python scripts/run_v1.py               # v1 back-test and monthly estimate, Test Valley, about 15 minutes
python scripts/run_v1.py --district brighton_hove   # second district, about 2 hours
python scripts/run_gp_layer.py --district test_valley   # GP layer on a finished run (seconds)
python scripts/v1_figures.py
```
Outputs are written to `outputs/` (v0) and `outputs/v1/`. GitHub Actions runs the tests on every pull request and the full v1 model once a month (see [docs/automation.md](docs/automation.md)).

## Data sources (all public)
- ONS Census 2021 via Nomis: TS044 Accommodation type (NM_2062_1), TS017 Household size (NM_2037_1), TS001 Residents by type (NM_2021_1)
- ONS small-area population estimates, 2021-based LSOAs (NM_2014_1), mid-2011 to mid-2025
- Extract: `data/raw/test_valley_lsoa.csv`, pulled from the Nomis API on 12 Dec 2026
- MHCLG energy performance certificates for new dwellings, Test Valley and Brighton and Hove, 2008–Nov 2026, counted by LSOA and month (`data/samples/`)
- NHS England Digital, Patients Registered at a GP Practice, LSOA files, April and July 2016–2026, summed over practices (`data/raw/gp_lsoa_apr_jul_2016_2026.csv`)
- VOA Council Tax stock of properties 2026, table CTSOP 4.1, properties by build year and LSOA (`data/raw/`)
- Full list, with licences and known problems: [docs/source_register.md](docs/source_register.md)

## Author
Divyansh Saxena – One Planet MBA (University of Exeter), BEng Civil Engineering.
