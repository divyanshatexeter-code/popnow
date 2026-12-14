> **Preview only.** Built on 14 Dec 2026 from the outputs committed to the repository, to show what the monthly shadow release looks like. The end of December was still two weeks away, so the December figure here is a projection. The first real release is due from the scheduled run on 3 January 2027.

# popnow shadow release (preview): population at the end of December 2026

> A *shadow* release: an experimental monthly estimate published alongside official figures so that its record can be checked over time. It is not an official statistic and is not used for any decision. Built only from public data.

## 1. Reference month and data vintage

- Reference date: last day of December 2026. Preview built 2026-12-14.
- Model: popnow v1 (new-homes layer), code commit `6841ac4`.
- ONS small-area population estimates: mid-2025 (anchor).
- EPC new-build certificates: lodged up to 2026-11 (MHCLG, Get energy performance of buildings data).
- VOA council tax stock by build year: published to build year 2025 (CTSOP 4.1, 31 March 2026).
- Census 2021: TS001, TS044, TS017 (ONS via Nomis).
- GP registrations: shown for comparison only, not used in the estimate.

## 2. What is counted

Usual residents living in households, at the end of the month, by 2021 LSOA, proxy water resource zone and district. People in communal establishments are shown separately. Visitors and second-home stays are excluded. Figures are rounded to the nearest 100 (10 for LSOAs); unrounded values are in the CSV files. The latest 5 months are **provisional** and will be revised (docs/specification.md, sections 2 and 4).

## 3. Estimates

### Test Valley

**Household residents at the end of December 2026: about 134,700** (90% range 133,600 to 135,900). Status: **provisional**.

Plus 1,600 people in communal establishments, held at the Census 2021 count (TS001), so about 136,300 usual residents in all.

Proxy water resource zones (whole LSOAs, each placed in the zone covering most of its area; Environment Agency WRZ boundaries, OGL):

| Zone | LSOAs | Household residents | 90% range |
|---|---|---|---|
| Hamps Andover (SWSHAD) | 41 | 66,500 | 65,600 to 67,500 |
| Hamps Rural (SWSHRU) | 18 | 29,600 | 29,300 to 30,000 |
| Southampton East (SWSHSE) | 10 | 17,400 | 17,200 to 17,700 |
| Southampton West (SWSHSW) | 8 | 14,000 | 13,700 to 14,300 |
| Hamps Winchester (SWSHWN) | 1 | 2,300 | 2,200 to 2,400 |
| Bournemouth (SWWBNM) | 2 | 3,300 | 3,200 to 3,400 |
| Veolia Water P (VWPTDW) | 1 | 1,500 | 1,400 to 1,700 |

**Change since last month:** about +20 (from 134,700 at the end of November 2026). Drivers: the model adds each LSOA's background trend plus residents of new homes, which arrive about 3 months after the home's energy certificate (estimated delay). New-build certificates lodged: not yet available for December, 16 in November (EPC extract in data/samples/). The model does not yet split the change into these parts exactly.

**Against ONS:** the latest ONS small-area estimate is for 30 June 2025: 135,700 usual residents, or 134,100 in households after taking off the Census communal count. This release is +0.5% above that household figure.

**Against the previous release:** none, this is the first.

| Month (end of) | Household residents | 90% range | Status | New-home data |
|---|---|---|---|---|
| Jun 2025 | 134,100 | 134,100 to 134,100 | anchored | recorded |
| Jul 2025 | 134,100 | 133,800 to 134,400 | estimated | recorded |
| Aug 2025 | 134,200 | 133,800 to 134,600 | estimated | recorded |
| Sep 2025 | 134,200 | 133,800 to 134,700 | estimated | recorded |
| Oct 2025 | 134,300 | 133,700 to 134,800 | estimated | recorded |
| Nov 2025 | 134,300 | 133,700 to 134,900 | estimated | recorded |
| Dec 2025 | 134,300 | 133,700 to 135,000 | estimated | recorded |
| Jan 2026 | 134,400 | 133,700 to 135,100 | estimated | recorded |
| Feb 2026 | 134,400 | 133,600 to 135,200 | estimated | recorded |
| Mar 2026 | 134,400 | 133,600 to 135,300 | estimated | recorded |
| Apr 2026 | 134,500 | 133,600 to 135,300 | estimated | recorded |
| May 2026 | 134,500 | 133,600 to 135,400 | estimated | recorded |
| Jun 2026 | 134,500 | 133,600 to 135,500 | estimated | recorded |
| Jul 2026 | 134,500 | 133,600 to 135,500 | estimated | recorded |
| Aug 2026 | 134,600 | 133,600 to 135,600 | provisional | recorded |
| Sep 2026 | 134,600 | 133,600 to 135,700 | provisional | recorded |
| Oct 2026 | 134,700 | 133,600 to 135,800 | provisional | recorded |
| Nov 2026 | 134,700 | 133,600 to 135,800 | provisional | recorded |
| Dec 2026 | 134,700 | 133,600 to 135,900 | provisional | extrapolated from last 12 months |

**Data-quality flags:**

- Model health checks H1, H5 fail in the back-test (model_health.csv). The ranges may be less reliable than stated.
- No new-home records yet for 2026-12: new homes there are filled from each LSOA's last 12 months.
- The EPC bulk download holds fewer new-build certificates since 2022 than MHCLG publishes (about half in 2026). v1 takes the number of new homes from VOA council tax records and only the timing from EPCs (docs/source_register.md, section 3). Query open with MHCLG.
- GP registrations (not used in this estimate) changed by -0.1% between July 2025 and July 2026 (137,800 to 137,600, NHS England Digital). NHS list cleaning in 2026 makes this an unreliable guide to real change (docs/gp_layer.md).

**Track record (back-test 2016–2025, one year ahead):** average error 1.69%, 90% ranges contained the truth 93% of the time; 11 of 11 pass/fail thresholds met.

### Brighton and Hove

**Household residents at the end of December 2026: about 277,600** (90% range 276,200 to 278,900). Status: **provisional**.

Plus 8,500 people in communal establishments, held at the Census 2021 count (TS001), so about 286,100 usual residents in all.

**Change since last month:** about +90 (from 277,500 at the end of November 2026). Drivers: the model adds each LSOA's background trend plus residents of new homes, which arrive about 4 months after the home's energy certificate (estimated delay). New-build certificates lodged: not yet available for December, 4 in November (EPC extract in data/samples/). The model does not yet split the change into these parts exactly.

**Against ONS:** the latest ONS small-area estimate is for 30 June 2025: 284,200 usual residents, or 275,700 in households after taking off the Census communal count. This release is +0.7% above that household figure.

**Against the previous release:** none, this is the first.

| Month (end of) | Household residents | 90% range | Status | New-home data |
|---|---|---|---|---|
| Jun 2025 | 275,700 | 275,700 to 275,700 | anchored | recorded |
| Jul 2025 | 275,800 | 275,500 to 276,100 | estimated | recorded |
| Aug 2025 | 276,000 | 275,500 to 276,400 | estimated | recorded |
| Sep 2025 | 276,100 | 275,600 to 276,700 | estimated | recorded |
| Oct 2025 | 276,300 | 275,600 to 276,900 | estimated | recorded |
| Nov 2025 | 276,400 | 275,600 to 277,100 | estimated | recorded |
| Dec 2025 | 276,500 | 275,700 to 277,200 | estimated | recorded |
| Jan 2026 | 276,600 | 275,700 to 277,400 | estimated | recorded |
| Feb 2026 | 276,700 | 275,800 to 277,600 | estimated | recorded |
| Mar 2026 | 276,800 | 275,800 to 277,700 | estimated | recorded |
| Apr 2026 | 276,900 | 275,900 to 277,900 | estimated | recorded |
| May 2026 | 277,000 | 275,900 to 278,000 | estimated | recorded |
| Jun 2026 | 277,000 | 276,000 to 278,200 | estimated | recorded |
| Jul 2026 | 277,100 | 276,000 to 278,300 | estimated | recorded |
| Aug 2026 | 277,200 | 276,100 to 278,400 | provisional | recorded |
| Sep 2026 | 277,300 | 276,100 to 278,600 | provisional | recorded |
| Oct 2026 | 277,400 | 276,200 to 278,700 | provisional | recorded |
| Nov 2026 | 277,500 | 276,200 to 278,800 | provisional | recorded |
| Dec 2026 | 277,600 | 276,200 to 278,900 | provisional | extrapolated from last 12 months |

**Data-quality flags:**

- The model fails pass/fail thresholds T1, T2, T9 in its back-test (specification section 6), so this estimate is not yet one the project would stand behind as a default.
- Model health checks H2, H3, H5 fail in the back-test (model_health.csv). The ranges may be less reliable than stated.
- The sampler for this month's fit did not fully settle (max R-hat 1.011, min effective sample size 282; targets 1.01 and 400).
- No new-home records yet for 2026-12: new homes there are filled from each LSOA's last 12 months.
- No water resource zone crosswalk for this district yet: district figures only.
- GP registrations (not used in this estimate) changed by -2.7% between July 2025 and July 2026 (323,900 to 315,200, NHS England Digital). NHS list cleaning in 2026 makes this an unreliable guide to real change (docs/gp_layer.md).

**Track record (back-test 2016–2025, one year ahead):** average error 1.92%, 90% ranges contained the truth 94% of the time; 8 of 11 pass/fail thresholds met.

## 4. What the ranges do not include

The 90% ranges cover only the uncertainty the model includes. They leave out:

- error in the ONS small-area estimates used as the starting point (anchor);
- changes in communal populations (care homes, halls, prisons) since Census 2021, which are held at the Census count;
- coding and boundary errors in public address and lookup files;
- differences in definition between sources (for example, GP list size against usual residents);
- any dependence between sources that has not been fully removed (ONS builds its estimates partly from GP registrations).

## 5. Revisions log

First release, nothing to revise yet. From the next release, every district revision over 0.5% is listed here with its cause.

Full history: `revisions_log.csv` in the release files.

## 6. What this means for water planning

- Test Valley: if a household population figure had been frozen at 30 June 2025, it would now be about 0.5% too low, so per capita consumption worked out on it would read about 0.5% too high (simple arithmetic on this release, not a measured consumption figure).
- Brighton and Hove: if a household population figure had been frozen at 30 June 2025, it would now be about 0.7% too low, so per capita consumption worked out on it would read about 0.7% too high (simple arithmetic on this release, not a measured consumption figure).
- The proxy zones are groups of whole LSOAs, not the companies' own zone definitions. They show the method, not a figure to use in a water resources plan.

---

Method and pass/fail rules: docs/specification.md. Results: docs/v1_results.md. Sources: docs/source_register.md. How this release is made: docs/shadow_release.md.
