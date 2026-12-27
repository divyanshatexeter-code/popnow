# Month by month since 2021: what popnow would have said

Run 27 December 2026. Every month from March 2021 to December 2026 was estimated again using only
official figures dated before it, then compared with the official figures.

## What can and cannot be matched

- **Official small-area figures are yearly**, for 30 June: England and Wales to 2025, Scotland to 2024,
  Northern Ireland 2021 to 2025. England and Wales also have Census day, 21 March 2021 (compared with
  the end-of-March estimate). Scotland's census was held in 2022 and is not loaded.
- **All other months are estimates that nothing official here can check.**
- Two versions were run. *Recent* starts from the latest 30 June before the month. *Published* starts from
  the latest figure that would have been out by then, assuming 2026 release delays (18 months, 27 in
  Scotland). *Published* is closest to real use.
- Northern Ireland starts in July 2022 (*recent*) because its current series begins in mid-2021.

## UK model: gap between popnow's total and the official total

| Matched date | England recent | England published | Wales recent | Wales published | Scotland recent | Scotland published | NI recent | NI published |
|---|---|---|---|---|---|---|---|---|
| March 2021 (census) | -0.20% | +0.27% | +0.05% | -0.61% | - | - | - | - |
| June 2021 | -0.20% | +0.35% | +0.21% | -0.38% | -0.13% | -0.18% | - | - |
| June 2022 | -0.74% | -0.97% | -0.80% | -0.47% | -0.63% | -0.39% | - | - |
| June 2023 | -0.64% | -1.67% | -0.74% | -1.68% | -1.04% | -2.13% | -0.51% | - |
| June 2024 | -0.07% | -0.90% | +0.15% | -0.67% | -0.12% | -2.60% | -0.39% | -0.90% |
| June 2025 | +0.31% | +0.06% | +0.31% | +0.34% | - | - | -0.03% | -0.42% |

## Average error per small area (popnow, then keeping the last official figure)

| Matched date | England recent | England published | Wales recent | Wales published | Scotland recent | Scotland published |
|---|---|---|---|---|---|---|
| March 2021 (census) | 2.15 / 2.27% | 2.62 / 3.08% | 2.03 / 2.10% | 2.55 / 2.72% | - | - |
| June 2021 | 1.50 / 2.12% | 2.00 / 2.99% | 1.78 / 1.91% | 2.37 / 2.58% | 2.68 / 2.90% | 5.06 / 5.54% |
| June 2022 | 1.53 / 1.95% | 1.90 / 3.12% | 1.66 / 1.74% | 2.32 / 2.68% | 2.50 / 2.60% | 4.96 / 5.40% |
| June 2023 | 1.37 / 1.95% | 2.27 / 3.15% | 1.51 / 1.65% | 2.45 / 2.62% | 2.47 / 2.56% | 4.84 / 5.19% |
| June 2024 | 1.24 / 1.79% | 1.77 / 3.02% | 1.39 / 1.41% | 1.98 / 2.31% | 2.24 / 2.31% | 4.92 / 4.98% |
| June 2025 | 1.35 / 1.69% | 1.69 / 2.63% | 1.33 / 1.38% | 1.88 / 2.06% | - | - |

Northern Ireland's estimate is the last official figure, so the two are always equal (2.43% to 3.86%).

## What it shows

1. **It fell behind the fast growth of 2022 to 2023.** The model learns from past years, and none of them
   grew that fast. Its council ranges failed too: in June 2023 only 48% of England's councils were inside
   the 90% range in the *published* version.
2. **It beat keeping the last figure per small area at every matched date** in England, Wales and Scotland.
3. **The monthly path is not smooth.** It jumps when a new official figure or a new June's data comes in.
   Within a year it is an interpolation, not a monthly measurement.
4. **Ranges are too narrow a few months ahead**: in March 2021 about 69% of England's areas were inside the
   90% range in the *recent* version.

![UK totals](../outputs/hindcast/fig_hindcast_nations.png)

## Detailed district model (v1, household residents, fits up to 30 June of each starting year)

| District | Version | June | Total gap | Official inside 90% range | Error per small area | Keeping last figure |
|---|---|---|---|---|---|---|
| Test Valley | recent | 2021 | -1.00% | no | 2.24% | 2.83% |
| Test Valley | recent | 2022 | -0.44% | yes | 1.82% | 2.54% |
| Test Valley | recent | 2023 | -0.66% | yes | 1.26% | 1.64% |
| Test Valley | recent | 2024 | -0.17% | yes | 1.31% | 1.50% |
| Test Valley | recent | 2025 | +0.11% | yes | 1.29% | 1.41% |
| Test Valley | published | 2021 | -0.83% | yes | 3.08% | 4.45% |
| Test Valley | published | 2022 | -1.33% | no | 2.82% | 4.51% |
| Test Valley | published | 2023 | -0.98% | yes | 2.08% | 3.35% |
| Test Valley | published | 2024 | -0.77% | yes | 1.86% | 2.42% |
| Test Valley | published | 2025 | -0.03% | yes | 1.86% | 2.20% |
| Brighton and Hove | recent | 2021 | +1.08% | no | 2.51% | 2.43% |
| Brighton and Hove | recent | 2022 | -0.50% | no | 2.14% | 2.25% |
| Brighton and Hove | recent | 2023 | -0.84% | no | 1.62% | 1.81% |
| Brighton and Hove | recent | 2024 | -0.11% | yes | 1.48% | 1.66% |
| Brighton and Hove | recent | 2025 | +0.93% | no | 1.95% | 1.91% |
| Brighton and Hove | published | 2021 | +2.08% | no | 3.23% | 3.01% |
| Brighton and Hove | published | 2022 | +0.68% | no | 2.88% | 3.02% |
| Brighton and Hove | published | 2023 | -1.25% | no | 2.45% | 2.83% |
| Brighton and Hove | published | 2024 | -1.02% | no | 2.43% | 2.75% |
| Brighton and Hove | published | 2025 | +0.41% | yes | 2.29% | 2.68% |

**Brighton and Hove's ranges are far too narrow**: the official total was inside them at 2 of 10 matches
(Test Valley 8 of 10). These runs use the new-homes file from before PR 9 (`report_type = 3`).

v1 has no GP data here. New-home records are read as known in each month. All fits converged on R-hat
within 1.014 with no divergences (the specification asks for 1.01, which Test Valley's 2022 start misses).

## Limits

- **The official series is today's revised one.** The figures for 2012 to 2020 were rebased after Census
  2021, so the March and June 2021 matches are flattered. First-release figures would give larger errors.
- Council tax build years come from the 2026 release, cut to the years that would have been published.
- GP data improves the match partly because ONS uses it as well (`docs/uk_model.md`).
- Release delays are assumed equal to 2026's. Real delays after Census 2021 were different.

Files: `outputs/hindcast/`. Run: `scripts/hindcast_uk.py`, `scripts/hindcast_v1.py DISTRICT`, `scripts/hindcast_report.py`.
