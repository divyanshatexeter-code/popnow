# Multi-source monthly model: pass/fail rules

Written 27 December 2026, **before the first back-test of this model**. Known at the time: the results of the
simpler UK model (`feat/uk-wide`), whose district error one year ahead in England is 0.52% with new homes and
0.57% without. No result of this model had been seen.

**Target.** All usual residents of each of the 361 UK local authorities (April 2023 boundaries), at each month end.

**Test.** For each year T from 2018 to 2025, the model is refitted with only what existed at 31 December T:
official mid-year estimates up to T-1 (one year ahead) or T-2 (two years ahead), and monthly sources up to December T.
It then estimates mid-T, which is scored against the official mid-T estimate. Error is the average of the absolute
percentage gap over local authorities.

| # | Check | Must |
|---|---|---|
| M1 | Error one year ahead, UK | below a frozen figure and below each area's own trend |
| M2 | Error two years ahead, UK | below both |
| M3 | Error one year ahead, England | below 0.52% (the simpler UK model with new homes) on that model's target years |
| M4 | 90% range coverage, one and two years ahead | 85% to 97% |
| M5 | Average signed error, one year ahead | between -0.25% and +0.25% |
| M6 | Each extra source (GP, payroll, new homes) | removing it must not lower the one-year error; if it does, the source is dropped |
| M7 | Sampler health for the final fit | R-hat at most 1.01, effective sample size at least 400 |

**Limits known in advance**
- The official series used is today's revised version, not the figures as first published.
- ONS builds its internal migration estimates from NHS registrations, so GP data and the target are not independent.
- Between one 30 June and the next there is no official figure to test against, except Census day (21 March 2021).
