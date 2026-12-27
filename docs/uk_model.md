# popnow UK: every small area in the four nations

## Pass/fail rules (written 26 December 2026, before the first four-nation run)

Known when these were written: the same model had been tried on the two pilot districts only.
Error is measured against the official estimate, all usual residents, per small area.

| # | Check, for each nation with a testable history | Must |
|---|---|---|
| U1 | Average error (MAPE), 1 year ahead | lower than both a frozen figure and the area's own trend |
| U2 | Average error, 2 years ahead | lower than both |
| U3 | 90% range coverage, 1 and 2 years ahead | 85% to 97% |
| U4 | Average signed error (bias), 1 year ahead | between -0.5% and +0.5% |
| U5 | District 90% range coverage, 1 year ahead | 85% to 97% |
| U6 | Area estimates add up to district and nation totals | exactly |

## What it covers

46,844 small areas in 361 districts: 33,755 in England and 1,917 in Wales (2021 LSOAs), 7,392 in
Scotland (2022 data zones) and 3,780 in Northern Ireland (2021 data zones). No area is missing.

It estimates **all usual residents**. The two pilot districts' v1 model estimates household
residents only, so the figures from the two models are not directly comparable.

This is a simpler model than v1 (`src/uk_model.py`). It uses past population growth only. It has
**no new-homes layer, no GP layer and no Bayesian fit**: v1 takes one to two hours per district and
its new-homes data is loaded for two districts only. "UK-wide" here means the coverage is national,
not that v1 has been rolled out nationally.

## Results (run 26 December 2026)

One-year average error per small area, targets mid-2017 to mid-2025 (Scotland to mid-2024, Northern
Ireland mid-2023 to mid-2025):

| Nation | popnow UK | Frozen figure | Own trend |
|---|---|---|---|
| England | **1.76%** | 1.87% | 1.91% |
| Wales | **1.61%** | 1.63% | 1.74% |
| Scotland | **2.59%** | 2.76% | 3.64% |
| Northern Ireland | 2.63% (is the frozen figure) | 2.63% | 3.39% |

- **The gain over a frozen figure is small**: about 6% less error in England and Scotland, about 1%
  in Wales. In Wales it was slightly worse than frozen for the latest two years.
- **The gain is in growing areas.** Where population grew over 10% from 2011 to 2021, England's error
  is 2.32% against 2.80% frozen (mid-2021 to mid-2025). Elsewhere it is level, 1.61% against 1.61%.
- **District totals** gain more: England 0.52% against 0.85%.

**Checks: 18 of 25 pass** (`outputs/uk/checks.csv`). The fails:
- **U5 fails in all four nations.** District 90% ranges held the official figure only 76% to 85% of
  the time (62.6% three years ahead in England). They are too narrow; do not rely on them.
- **Northern Ireland fails U1 and U2 by design**: it falls back to the frozen figure, so it cannot
  beat it. It has only five published years, and it narrowly fails U3 two years ahead (84.6%).

Estimates run low as they look further ahead: three years out, England's district totals are 1.1% under
on average.

### Changes made after seeing the first run

The first run passed 17 of 25. Two changes followed, so treat them as informed by the test data:
1. Northern Ireland borrowed the other nations' growth pattern and did worse than a frozen figure
   (2.81% against 2.63%). Nations with fewer than six published years now keep the last figure.
2. District ranges now use errors from forecasts re-made at earlier dates. Coverage moved only slightly
   and U5 still fails. No further tuning was done to make it pass.

## Comparison with ONS's admin-based estimates (ABPE)

ONS publishes ABPEs for **local authorities in England and Wales only**; the latest file is mid-2022 to
mid-2024 (published 30 July 2025). There are none in it for LSOAs, Scotland or Northern Ireland. ONS
labels them official statistics in development, not for policy use, and said in March 2026 that it was
not adopting them as the official estimates.

Average gap from the official mid-2024 estimate, 318 districts:

| Estimate of mid-2024 | Average gap | Within 1% |
|---|---|---|
| popnow, from mid-2023 official figures | 0.44% | 94% |
| ABPE | 0.49% | 87% |
| popnow, from mid-2022 official figures | 1.40% | 33% |
| Frozen at mid-2023 | 1.04% | 53% |

**This does not show popnow is as good as ABPE.** popnow starts from the official series and is scored
against it. ABPE is built separately from administrative records, and the official figures are not the
truth either.

## Current estimate (provisional), end of December 2026

| Nation | Last official figure | popnow, December 2026 |
|---|---|---|
| England | 58,834,812 (mid-2025) | about 59.23 million |
| Wales | 3,175,181 (mid-2025) | about 3.18 million |
| Scotland | 5,543,300 (mid-2024) | about 5.55 million |
| Northern Ireland | 1,928,457 (mid-2025) | 1.93 million (unchanged by design) |

UK total about 69.9 million. National totals have no tested range. In the back-test they were out by up
to 1% one year ahead, 2.1% two years ahead and 2.9% three years ahead.

## Other limits

- The back-test uses today's revised official series, not the figures as first published, so real-time
  errors would be larger. They also appear many months after the date they describe (mid-2025 for England and Wales: 1 December 2026).
- ONS builds its small-area estimates partly from GP registrations, so error against them is not error
  against a head count.
- District names in England are as at April 2023.
- Between two forecast years the monthly figure is a straight-line interpolation: there is no monthly data
  in it.

## Sources

- ONS small-area estimates mid-2011 to mid-2025: Nomis dataset NM_2014_1, updated 1 December 2026
- NRS, 2022 data zones, mid-2011 to mid-2024: https://www.nrscotland.gov.uk/publications/small-area-population-estimates-for-mid-2011-to-mid-2024-2022-data-zones/
- NISRA, data zones, mid-2021 to mid-2025: https://www.nisra.gov.uk/publications/2025-mid-year-population-estimates-small-geographical-areas-within-northern-ireland
- NISRA data zone boundaries (district names): https://www.nisra.gov.uk/publications/data-zone-boundaries-gis-format
- ONS ABPE file: https://www.ons.gov.uk/peoplepopulationandcommunity/populationandmigration/populationestimates/datasets/adminbasedpopulationestimatesforlocalauthoritiesinenglandandwales
- ONS decision on ABPE, March 2026: https://www.ons.gov.uk/peoplepopulationandcommunity/populationandmigration/populationestimates/articles/assessmentofcriteriaformovingtoadminbasedpopulationestimatesasofficialestimatesofpopulationenglandandwales/2026

## Run it

    python scripts/run_uk.py --month 2026-12    # about a minute on 4 cores
    python scripts/compare_uk.py                # ABPE comparison and fast-growing areas

## Adding new homes and GP registrations: the rule (written 27 December 2026, before the test)

A signal is kept for a nation only if, on years the model had not seen, it lowers the average error per
area at **both** one and two years ahead, **and** does so in more than half of the years tested. New
homes are tested against the growth-only model; GP is then tested against whichever model won.

District ranges: one further change was fixed on 27 December 2026 before its test. Errors are split into a
shock shared by all districts in a year and district-level scatter. The shared part is widened for having
few past years (Student t). If U5 still fails, it is reported as a fail and left alone.
