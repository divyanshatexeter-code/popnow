# popnow – small-area population nowcasting on public data

An open, reproducible test of the population-estimation approach I designed during my MBA consultancy for a UK water company (2026). That project worked with confidential company records. **This repository uses only public ONS data and contains no company data.**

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

## Results (run 12 Dec 2026)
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

The honest reading: in established areas every method is within about 1.5%. **All the error sits in the new-build areas**, where the frozen figure is out by 6.8% a year. Pooling growth across areas does not fix that. What fixes it is evidence about new homes – the "population flows" layer that this public data set does not contain.

**Monthly nowcast, December 2026 (provisional):** about **135,900 people** (90% range 134,100–137,900), rolled forward from the mid-2025 estimate.

## What it shows about the approach
1. A single frozen number hides large local errors. Report a range, flag recent months as provisional, and revise.
2. Local detail must earn its place. Type ratios borrowed from elsewhere can create false precision.
3. Growth comes from new housing. The next data layer has to be housing completions, new connections or GP registrations, not more statistical smoothing.

## Next steps
- Add a new-homes layer: council housing completions or EPC records for new dwellings, to model flows into new estates.
- Add NHS GP registrations by LSOA (monthly) as a timely population signal, with its known coverage bias modelled.
- Add a spatial crosswalk from LSOAs to water resource zones (address-weighted) and carry the allocation uncertainty forward.
- Run a second contrasting district (urban or coastal).

## Run it
```
pip install pymc arviz pandas matplotlib
python run_all.py      # about 10 minutes on a laptop
```
Outputs are written to `outputs/` (CSV results, `summary.json`, figures).

## Data sources (all public, Open Government Licence)
- ONS Census 2021 via Nomis: TS044 Accommodation type (NM_2062_1), TS017 Household size (NM_2037_1), TS001 Residents by type (NM_2021_1)
- ONS small-area population estimates, 2021-based LSOAs (NM_2014_1), mid-2011 to mid-2025
- Extract: `data/raw/test_valley_lsoa.csv`, pulled from the Nomis API on 12 Dec 2026

## Author
Divyansh Saxena – One Planet MBA (University of Exeter), BEng Civil Engineering.
