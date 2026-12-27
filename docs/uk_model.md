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

This is a simpler model than v1 (`src/uk_model.py`), not v1 rolled out nationally: it is not Bayesian, and
it has no monthly new-build certificates. It learns from past population growth and, since 27 December 2026,
from new homes (England and Wales, council tax records) and GP registrations (England, April releases).

## Results (run 27 December 2026)

Average error per small area, one year ahead, targets mid-2017 to mid-2025 (Scotland to mid-2024, Northern
Ireland mid-2023 to mid-2025):

| Nation | popnow UK | Growth only (26 Dec version) | Frozen figure |
|---|---|---|---|
| England | **1.45%** | 1.76% | 1.87% |
| Wales | **1.55%** | 1.61% | 1.63% |
| Scotland | **2.59%** | 2.59% | 2.76% |
| Northern Ireland | 2.63% (is the frozen figure) | 2.63% | 2.63% |

GP data can only be used from starting year 2018, so England's figure mixes years with and without it.

**What each signal added in England**, on the unseen years where all versions can run
(`outputs/uk/signal_test.csv`):

| Model | 1 year ahead (7 years) | 2 years ahead (5 years) |
|---|---|---|
| Frozen figure | 1.87% | 2.98% |
| Growth only | 1.75% | 2.79% |
| + new homes | 1.69% | 2.51% |
| + new homes + GP | **1.37%** | **1.93%** |

Both signals lowered the error in every year tested, in Wales too for new homes, so the rule below keeps both
(`outputs/uk/signal_decision.csv`; its new-homes rows cover more years, so its averages differ). **The GP gain is flattered**: ONS builds its small-area estimates partly from
GP registrations, so this partly measures agreement with ONS's own input. GP adds nothing at council level one
year ahead (0.52% with and without it).

**Checks: 21 of 25 pass** (`outputs/uk/checks.csv`). All four fails are in Northern Ireland: it falls back to the
frozen figure so cannot beat it (U1, U2), its area ranges are slightly narrow two years ahead (84.6%), and its
council ranges are too wide (100% coverage). The rules only test council ranges one year ahead. **Further ahead
they are still too narrow**: England 80% at two years and 70% at three.

### Changes made after seeing the first run

The first run passed 17 of 25. Two changes followed, so treat them as informed by the test data:
1. Northern Ireland borrowed the other nations' growth pattern and did worse than a frozen figure
   (2.81% against 2.63%). Nations with fewer than six published years now keep the last figure.
2. District ranges now use errors from forecasts re-made at earlier dates. Coverage moved only slightly.

On 27 December the shared-shock range below was added, after which U5 passes in England, Scotland and Wales.
U5 was failing when that change was designed, so its pass is weaker evidence than a pass first time.

## Comparison with ONS's admin-based estimates (ABPE)

ONS publishes ABPEs for **local authorities in England and Wales only**; the latest file is mid-2022 to
mid-2024 (published 30 July 2025). There are none in it for LSOAs, Scotland or Northern Ireland. ONS
labels them official statistics in development, not for policy use, and said in March 2026 that it was
not adopting them as the official estimates.

Average gap from the official mid-2024 estimate, 318 districts:

| Estimate of mid-2024 | Average gap | Within 1% |
|---|---|---|
| popnow, from mid-2023 official figures | 0.34% | 97% |
| ABPE | 0.49% | 87% |
| popnow, from mid-2022 official figures | 0.99% | 57% |
| Frozen at mid-2023 | 1.04% | 53% |

**This does not show popnow is as good as ABPE.** popnow starts from the official series and is scored
against it. ABPE is built separately from administrative records, and the official figures are not the
truth either.

## Current estimate (provisional), end of December 2026

| Nation | Last official figure | popnow, December 2026 |
|---|---|---|
| England | 58,834,812 (mid-2025) | about 59.12 million |
| Wales | 3,175,181 (mid-2025) | about 3.18 million |
| Scotland | 5,543,300 (mid-2024) | about 5.55 million |
| Northern Ireland | 1,928,457 (mid-2025) | 1.93 million (unchanged by design) |

UK total about 69.8 million. National totals have no tested range; see `docs/hindcast.md` for how far out they
have been. The NHS cleaned GP lists in 2026. That is corrected with an estimated step (3.6% of each area's
over-count), which cannot be checked until the mid-2026 figures are published.

## Other limits

- The back-test uses today's revised official series, not the figures as first published, so real-time
  errors would be larger. They also appear many months after the date they describe (mid-2025 for England and Wales: 1 December 2026).
- ONS builds its small-area estimates partly from GP registrations, so error against them is not error
  against a head count.
- District names in England are as at April 2023.
- Between two forecast years the monthly figure is a straight-line interpolation: there is no monthly data
  in it.
- Council tax counts are rounded to 10 and small counts are hidden, and are read from the 2026 release for
  every year.

## Sources

- VOA council tax stock 2026, table CTSOP4.1: https://assets.publishing.service.gov.uk/media/6aa93b422f29b388848184b8/CTSOP_4_1.zip
- NHS England Digital, Patients Registered at a GP Practice, April LSOA files 2016 to 2026: https://digital.nhs.uk/data-and-information/publications/statistical/patients-registered-at-a-gp-practice
- ONS 2011 to 2021 LSOA exact-fit lookup (LSOA11_LSOA21_LAD22_EW_LU_v5), Open Geography Portal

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
few past years (Student t). If U5 still fails, it is reported as a fail and left alone. (A bug that left Northern
Ireland's ranges blank was then fixed.)
