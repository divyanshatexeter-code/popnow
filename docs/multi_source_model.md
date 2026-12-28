# popnow multi-source model: monthly population for every UK council area

Built 27 December 2026. Rules were fixed first, in `docs/multi_source_rules.md`. Provisional; not official statistics.

## What it does

It estimates all usual residents at each month end, January 2015 to December 2026, for all 361 UK local
authorities (April 2023 boundaries), with a 90% range. It combines seven public sources, because each one sees only
part of the picture:

| Source | How often | What it tells the model | Its weakness, and how the model treats it |
|---|---|---|---|
| Official mid-year estimates (ONS, NRS, NISRA) | yearly | the level | 6 to 18 months old by the time it is needed |
| Births, in the same tables | yearly | people added | after mid-2025 the latest year is carried forward |
| Deaths registered (ONS) | monthly | people lost | England and Wales only; elsewhere the latest year is carried forward |
| Net migration as first published (ONS) | twice a year | national growth | has since been revised by about 145,000 on average |
| Provisional UK total, mid-2026 (ONS) | yearly | national level | no local detail |
| Payrolled employees by home area (HMRC, ONS) | monthly | which areas are gaining people | jobs are not people: the link drifts, area by area |
| Patients registered with a GP (NHS England) | monthly | which areas are gaining people | England only; people register late; lists are inflated and were cleaned in 2026 |

Council Tax new-home counts were an eighth source. They were tested and dropped: at council level they made the
error slightly worse (0.428% against 0.421%).

## How it works

1. **A national account.** Last official total + births - deaths + net migration as published at the time.
2. **Each area's share of its nation** is a hidden monthly number that moves with local births, deaths and migration.
   Official estimates, GP lists and payroll are noisy readings of it, each with its own drifting bias, and a delay
   for GP. GP and payroll count only relative to the national total, so a national step such as the 2026 GP list
   cleaning does not move the estimate.
3. **Uneven volatility.** Areas with a volatile history (student cities, central London) get wider ranges, pooled
   towards the typical area.
4. **Fitting.** The hidden monthly values are integrated out exactly (Kalman filter). Six settings are estimated by
   MCMC: worst R-hat 1.008, smallest effective sample 683.

Four settings are assumptions, not estimates: a three-month average delay before people reach the GP register, a
one-for-one link between residents and payrolled jobs, and the monthly reading errors of GP and payroll.

**What it shares with ONS's Dynamic Population Model:** a population account of stocks and flows; sources with their
own coverage and error; a Bayesian fit. **What differs:** ONS works by single year of age and sex from linked
person-level records, estimates coverage against the census, and fits once a year for England and Wales. This model
uses published totals only, has no age or sex, runs monthly and covers the UK.

## Results

Each year from 2018 to 2025 was estimated using only sources dated up to that December, then compared with the
official figure. Average error per area:

| | One year ahead | Two years ahead |
|---|---|---|
| **This model** | **0.42%** | **0.72%** |
| Without GP | 0.42% (0.424 against 0.421) | 0.72% (0.724 against 0.719) |
| Without payroll | 0.45% | 0.80% |
| Official figures, births, deaths, migration only | 0.46% | 0.84% |
| Area's own three-year trend | 0.55% | 0.99% |
| Every area grows at the national rate | 0.57% | 1.02% |
| Last official figure, frozen | 0.80% | 1.50% |

Against the simpler UK model (`docs/uk_model.md` on `feat/uk-wide`) in the same test years, one year ahead:
England 0.44% against 0.49%, Wales 0.38% against 0.41%, Scotland 0.35% against 0.39%, Northern Ireland 0.26% against
0.35%. That model uses new homes and GP lists in England.

| Rule | Result |
|---|---|
| M1, M2: beats frozen and own trend | pass |
| M3: England below 0.52% | pass (0.44%) |
| M4: 90% ranges hold 85% to 97% | pass, narrowly: 87.7% one year ahead, 85.1% two years ahead |
| M5: average signed error within 0.25% | pass (-0.11%) |
| M6: each source must not make things worse | GP and payroll pass; new homes failed and were dropped |
| M7: sampler health | pass |

## Read this before using it

- **The final version was the fourth tried.** The first left the GP delay and payroll link free and gave 0.437%.
  Later versions were chosen partly by looking at these same test years, so expect real-world error to be somewhat
  higher than 0.42%.
- **GP lists add almost nothing here** once payroll is in. ONS also uses NHS registrations in its own estimates, so even
  that small gain is not independent evidence.
- **The ranges were too narrow in the pandemic years.** For mid-2021 they held only 67% of areas, for mid-2022 80%.
- **City of London and the Isles of Scilly are unreliable.** City of London was 23% out for 2022.
- **The target is ONS's estimate, not a head count.** The official series used is today's revised version, not the
  figures as first published, so a live run would have done worse. The size of migration revisions used for the ranges
  also comes from 2022 to 2025.
- **Months between one June and the next are not tested.** No official monthly figure exists. National migration is
  spread evenly through the year. The regular calendar pattern in GP lists is removed, so September student moves will
  not show.
- No split by age, sex, or household and communal residents, and nothing below council level yet.

## Estimate for the end of December 2026 (provisional)

UK: about 69.60 million (90% range 69.45 to 69.76 million). ONS's provisional figure for 30 June 2026 is 69,564,000.
This replaces the earlier simple model's 69.9 million, which carried forward growth from years of much higher migration
(ONS net migration: 924,000 in the year to June 2023, 77,000 in the year to June 2026).

Area estimates: `outputs/multi/districts_2026-12.csv`. Every month: `outputs/multi/monthly_districts.csv.gz`.

## Extra sources tested on 28 December 2026

None of these is used in the estimates. Each was screened outside the model: does it explain what the final model still
gets wrong one year ahead, using only what earlier years would have taught us? Average error across councils:

| Source | Years tested | Without | With | Decision |
|---|---|---|---|---|
| National Insurance registrations to overseas adults (DWP), rate per resident | 2019-2025 | 0.450% | 0.455% | not used |
| The same, change in rate on the year before | 2020-2025 | 0.477% | 0.490% | not used, worth another look |
| School pupils aged 5 to 15 (DfE), growth, England | 2019-2025 | 0.527% | 0.526% | not used, no real gain |
| Student numbers (HESA) | - | - | - | no usable council table found |

- **The change in registrations is the interesting one.** It made 2021 much worse (0.660% to 0.837%), when the pandemic
  cut registrations, and helped on average over 2022-2025 (0.461% to 0.435%). Leaving out 2021 after seeing the result
  would be choosing the answer, so it stays out until more years are available.
- **This is a screen, not a refit** with the source inside the model.
- **National Insurance gaps:** 12 councils are missing at least one year from 2018 to 2021, because those cells were masked
  when the table was copied. Northern Ireland is not in the table used.
- **Pupils:** published by education authority, so only 124 to 132 of the 296 English councils could be tested.
- **Students:** the HESA site refused automated access. A search found tables by university and by home address before
  study, not by the council where students live in term time.

Results: `outputs/multi/extra_sources_screen.csv`.

## Run it

    python scripts/backtest_multisource.py      # about 20 seconds on 4 cores
    python scripts/screen_extra_sources.py      # a few seconds: the extra sources above
    python scripts/run_multisource.py           # about a minute
    python scripts/build_multisource_data.py    # rebuild inputs from the downloads in data/multi/sources.csv

ONS method: https://www.ons.gov.uk/peoplepopulationandcommunity/populationandmigration/populationestimates/methodologies/midyearadminbasedpopulationestimatesforenglandandwalesqualityandmethodsguide
