# popnow specification (v1, draft)

Status: **draft for review**. Written 14 December 2026, before any v1 model is fitted.
Owner: Divyansh Saxena.

This document fixes what popnow estimates, for which areas, and how it will be judged.
The pass/fail thresholds in section 6 are written **before** fitting so that the results
cannot quietly shape the targets. Any later change to a threshold must be logged in
section 9 with the date and reason.

How to read the sources in this document:
- **[Source]** means a published document or data set says it.
- **[v0]** means it comes from this repository's own v0 run (12 December 2026). Every v0
  number can be reproduced with `python run_all.py` followed by
  `python scripts/spec_baselines.py`, which writes `outputs/spec_baselines.csv`.
- **[Choice]** means a decision made for this project, with the reason given.
- **[To verify]** means it has not been checked yet and must not be relied on.

---

## 1. Purpose

popnow estimates how many people live in small areas of England **each month**, with an
honest range, using only public data. Official small-area estimates are published once a
year, for 30 June, and arrive some time after that date. popnow fills the months in
between and the months since the latest published figure.

Intended users: water companies (population is the denominator of per capita
consumption), energy networks, councils and health planners. popnow is a personal,
open-source project. It contains no company data.

## 2. What is being estimated (the target)

| Item | Definition | Basis |
|---|---|---|
| Population | **Usual residents living in households** | [Choice] Matches what a water company bills as household population and what Census 2021 TS001 separates out. |
| Usual resident | Census 2021 definition: someone who is in the UK and has stayed or intends to stay 12 months or more, or has a permanent UK address and is abroad for less than 12 months | [Source] ONS Census 2021 dictionary. [To verify] exact wording before publishing. |
| Household | One person living alone, or a group sharing cooking facilities and a living room or dining area, at the same address | [Source] ONS Census 2021 dictionary. [To verify] exact wording. |
| Communal residents | People in care homes, halls of residence, prisons, barracks and similar | Estimated and reported **separately**, never mixed into the household figure. Held at the Census 2021 count (TS001) until a communal layer exists. |
| Students | Counted at their term-time address, as in Census 2021 | [Source] ONS. Those in halls are communal residents; those in shared houses are household residents. |
| Visitors and seasonal population | Tourists, second-home stays, short-term lets | **Excluded.** May later be reported as a separate seasonal signal, never added to residents. |
| Reference date | The **last day** of each calendar month | [Choice] Makes the June value directly comparable with the ONS mid-year estimate for 30 June. |
| Unit of the estimate | Number of people, reported rounded to the nearest 10 for LSOAs and the nearest 100 for districts and zones | [Choice] Avoids false precision. Unrounded values are kept in the machine-readable outputs. |

Core definition (layer C and D of the method):

> N(zone, month) = sum over homes in the zone of (home is occupied) × (number of usual residents in it)

In practice, at LSOA level and on public data:

> household population = dwellings × share occupied × residents per occupied home

each part with its own uncertainty.

### 2.1 Important gap between the target and the test data

The ONS small-area population estimates used in the v0 back-test count **all usual
residents, households and communal together** [Source: ONS SAPE definition, to verify
wording]. The target here is household residents only. In Test Valley, Census 2021
recorded 1,632 communal residents out of 130,494 usual residents (about 1.3%)
[v0, from TS001 in `data/raw/test_valley_lsoa.csv`].

Rule for v1 validation [Choice]: compare like with like. Either (a) subtract the Census
2021 communal count per LSOA from the ONS estimate and state that this assumes communal
numbers did not change, or (b) score the model on all usual residents and add the
communal figure to the household estimate. v1 will use (a) and report (b) as a
sensitivity check. Neither is perfect, and the report will say so.

## 3. Geography

| Level | Definition | Status |
|---|---|---|
| LSOA | 2021 Lower layer Super Output Areas (England and Wales) | [Source] ONS Open Geography. In use in v0. |
| District | Local authority district (first: Test Valley, Nomis geography 645923059) | In use in v0. |
| Proxy zone | A group of whole LSOAs standing in for a water resource zone | [Choice] Used until public WRZ boundaries are confirmed. Its LSOA list will be stored in a versioned file and listed in the release. |
| Water resource zone | Real WRZ boundary | [To verify] whether a public, licensed boundary file exists. A separate thread is checking. |

Rules:
- LSOA estimates must add up exactly to the district total and to each zone total that is
  built from whole LSOAs.
- Once address-weighted allocation is used to split LSOAs across a boundary, each
  allocation is recorded as one of: direct, dwelling-weighted, population-weighted,
  model-based, unresolved. Allocation uncertainty is carried into the zone range.

## 4. Time, provisional months and revisions

- **Frequency:** monthly.
- **Anchor:** the latest ONS mid-year estimate (30 June). At the time of v0 this was
  mid-2025 [v0 extract, pulled 12 December 2026].
- **Provisional months [Choice]:** the latest **5 months** of any release are marked
  *provisional*. The project plan allows 4 to 5; 5 is chosen because the timely public
  signals (GP registrations, new-home records) are known to record moves late, and the
  size of that delay in public data has not yet been measured [To verify]. This will be
  reviewed once the delay has been measured from public data.
- Months between the latest mid-year anchor and the provisional window are marked
  *estimated*. Months that have been anchored by a published mid-year figure are marked
  *anchored*.
- **Revisions:** every release keeps the previous release's figures. A revisions log
  records each change, its size and its cause (new data, new anchor, model change).

## 5. Data sources and their roles

Each source has one main role. A source used to build the estimate is not also used to
judge it.

| Source | Role | Geography and timing | Status |
|---|---|---|---|
| Census 2021 TS001, TS017, TS044 (via Nomis) | Anchor (2021 level); occupancy evidence; communal count | LSOA, 21 March 2021 | In v0 |
| ONS small-area population estimates, mid-2011 to mid-2025 (Nomis NM_2014_1) | Anchor (annual level) and **validation truth** in back-tests | LSOA, 30 June each year | In v0 |
| NHS GP registrations by LSOA | Flow / timely signal, with modelled over-coverage and lag | Monthly | [To verify] availability and licence |
| VOA council tax stock of properties | Property stock (dwelling counts) | LSOA, annual | [To verify] availability at LSOA level |
| EPC new-build lodgements | New-home timing (flow) | Address / postcode, monthly | [To verify] access terms and coverage |
| OS Open UPRN + ONS postcode lookup | Property backbone and spatial crosswalk | Address point | [To verify] fitness for allocation |
| MHCLG net additional dwellings | Check on new-home counts | District, annual | [To verify] |
| Water resource zone boundaries | Target zones | Polygon | [To verify] |

**Dependence warning [Source, to verify detail]:** recent ONS population estimates draw
on administrative data that include GP registers. If GP registrations are used as an
input, the ONS estimates for the same period are not an independent check of them. The
model must not treat the two as independent evidence, and the validation section
(6.4) says how this is handled.

The full source register (owner, licence, reference date, coverage, dependence) is phase 2
of the plan and will live in `docs/source_register.md`.

## 6. Pass/fail thresholds (fixed before fitting)

### 6.1 Test set-up

- **Area:** Test Valley, all 81 LSOAs.
- **Back-test:** rolling origin, origins 2016 to 2024, horizons 1 and 3 years, using only
  data available at each origin. Same design as v0 so the results are comparable.
- **Truth:** ONS mid-year estimates (adjusted for communal residents as in 2.1).
- **Error measure:** absolute percentage error per LSOA and year, averaged (MAPE). Also
  the 90th percentile error and the mean signed error (bias).
- **High-growth LSOAs [Choice]:** published population grew by more than 10% between
  mid-2011 and mid-2021. This gives **19 of 81** LSOAs [v0]. The other 62 are
  *established*. The definition is fixed now and will not be changed to flatter results.
  (The README's "new-build areas" wording describes the same idea; the README figure of
  6.8% a year uses a different cut and will be aligned to this definition.)
- **Benchmarks:** the v0 methods (frozen, district growth, own trend, hierarchical Bayes
  growth), re-run on exactly the same truth.

### 6.2 v0 baselines (1-year ahead) [v0, `outputs/spec_baselines.csv`]

| Group | Frozen | Own trend | v0 Bayes | v0 Bayes 90% coverage | v0 Bayes median 90% width |
|---|---|---|---|---|---|
| All 81 LSOAs | 2.28% | **2.03%** | 2.27% | 95.6% | 9.3% of the estimate |
| Established (62) | 1.31% | 1.44% | **1.33%** | 95.3% | 8.4% |
| High-growth (19) | 5.43% | **3.96%** | 5.36% | 96.5% | 38.9% |

Bias (mean signed error) in high-growth LSOAs: frozen −5.1%, own trend +2.6%,
v0 Bayes −5.0% [v0]. The frozen figure undercounts; own trend overshoots once estates
are complete.

What v0 shows: the v0 Bayes intervals reach their coverage by being **very wide**,
especially in high-growth areas. Coverage alone is therefore not a pass. v1 must also
make the ranges narrower.

### 6.3 Thresholds for the v1 model (Test Valley)

The v1 model (with a new-homes layer) **passes** only if it meets every *must* line.
*Target* lines are what good looks like and are reported, but do not block.

| # | Check | Must | Target | v0 reference |
|---|---|---|---|---|
| T1 | MAPE, all LSOAs, 1 year ahead | < 2.03% (beats own trend) | ≤ 1.80% | 2.03% own trend |
| T2 | MAPE, high-growth LSOAs, 1 year ahead | ≤ 3.50% | ≤ 3.00% | 3.96% own trend |
| T3 | MAPE, established LSOAs, 1 year ahead | ≤ 1.40% (no worse where things already work) | ≤ 1.30% | 1.33% v0 Bayes |
| T4 | 90th percentile error, all LSOAs, 1 year ahead | ≤ 4.50% | ≤ 4.00% | 4.50% own trend |
| T5 | Bias, high-growth LSOAs, 1 year ahead | between −2.0% and +2.0% | between −1.0% and +1.0% | −5.0% v0 Bayes, +2.6% own trend |
| T6 | Bias, all LSOAs, 1 year ahead | between −0.5% and +0.5% | — | −1.0% v0 Bayes |
| T7 | 90% interval coverage, all LSOAs | between 85% and 97% | between 88% and 94% | 95.6% |
| T8 | 90% interval coverage, high-growth LSOAs | ≥ 80% | ≥ 85% | 96.5% |
| T9 | Median 90% interval width, all LSOAs | ≤ 7.0% of the estimate | ≤ 5.0% | 9.3% |
| T10 | Median 90% interval width, high-growth LSOAs | ≤ 20% | ≤ 12% | 38.9% |
| T11 | MAPE, all LSOAs, 3 years ahead | ≤ 5.29% (beats frozen) | ≤ 4.50% | 5.29% frozen |
| T12 | Occupancy layer, 10-fold cross-validation MAPE | ≤ 5.69% | ≤ 5.00% | 5.69% (pass 2) |
| T13 | Occupancy layer, 90% interval coverage | between 85% and 97% | between 88% and 94% | 86.4% |

Why these numbers [Choice]:
- T1, T2, T4, T11 and T12 require beating the best v0 method, not just matching it.
- T3 stops a new layer from making established areas worse to gain in new-build areas.
- T5 and T6 matter for water use: a population that is biased low makes per capita
  consumption read too high.
- T7 to T10 require intervals that are both honest (coverage) and useful (width). An
  interval that covers the truth by being enormous fails.
- Coverage on 19 LSOAs over 9 origins is noisy, so T8 is looser than T7.

### 6.4 Model health checks (must pass before any result is reported)

| # | Check | Must |
|---|---|---|
| H1 | Prior predictive check | Simulated residents per occupied home fall between 1.0 and 4.0 for at least 99% of draws; simulated annual LSOA change falls between −15% and +40% for at least 99% of draws. Results saved as a figure. |
| H2 | Convergence | R-hat ≤ 1.01 for every parameter |
| H3 | Effective sample size | Bulk and tail ESS ≥ 400 for every parameter |
| H4 | Sampler | Zero divergent transitions after tuning |
| H5 | Posterior predictive check | Observed LSOA totals fall inside the posterior predictive 90% range for 85% to 97% of LSOAs |
| H6 | Totals reconcile | LSOA estimates add up exactly to district and zone totals; household + communal = total, for every month and every draw summary |
| H7 | No look-ahead | A test confirms that no input dated after the back-test origin is read |
| H8 | Source dependence | If GP registrations are an input, the back-test is repeated scoring only against years before that input was used by ONS, or the overlap is stated as a limitation [To verify which years apply] |

### 6.5 Monthly figures

There is no published monthly truth for LSOAs, so monthly accuracy cannot be scored
directly. Instead:

| # | Check | Must |
|---|---|---|
| M1 | Revision on new anchor | When a new ONS mid-year estimate is published, the district June figure from the last provisional release lies inside its 90% range |
| M2 | Revision log | Every revision larger than 0.5% at district level is explained in the revisions log |
| M3 | Smoothness | No month-to-month district change larger than 1% without a named driver (for example a large estate handover) |

### 6.6 Second, contrasting district

Before the second district is run, its baselines (frozen, own trend, v0 Bayes) will be
computed and added to this document, and thresholds T1 to T10 will be restated relative
to **that district's** own-trend benchmark, using the same rules as 6.3. The choice of
district (Brighton and Hove or Isle of Wight) is still open.

### 6.7 What happens on a fail

- A layer that fails a *must* line is not switched on by default. It stays in the
  repository, the failure is reported in the README, and the simpler model stays the
  default.
- Thresholds are not loosened after seeing results. If one turns out to be wrong in
  principle, the change goes in section 9 with its reason and both results are shown.

## 7. Outputs of each monthly release

Each release (one folder per reference month) contains:

1. Reference month and data vintage of every input.
2. Population scope (section 2).
3. Central estimate by LSOA, proxy zone and district, rounded as in section 2.
4. 90% range, plus a list of known risks **not** included in the range (section 8).
5. Status of each month: anchored, estimated or provisional.
6. Change since last month and what drove it.
7. Comparison with the latest ONS estimate and with the previous release.
8. Data-quality flags.
9. Revisions log.
10. A short note on what the figures mean for per capita consumption and water resource
    planning.

Column-level definitions are in `docs/data_dictionary.md`.

## 8. What the ranges do not cover

The 90% ranges only reflect the uncertainty the model includes. They do **not** include:

- error in the ONS estimates used as anchors and truth;
- changes in communal populations since Census 2021;
- coding and boundary errors in public address and lookup files;
- definitional differences between sources (for example GP list size versus usual
  residents);
- the effect of any source dependence not fully removed (6.4, H8).

These are listed in each release so a reader does not over-read the range.

## 9. Change log

| Date | Change | Reason |
|---|---|---|
| 14 Dec 2026 | First draft | Written before fitting v1 |
| 14 Dec 2026 | H7 clarified: "origin" for timely inputs means the **decision date**, 30 June of the target year. The v1 back-test estimate for 30 June of year Y may read EPC lodgements up to that date and VOA build years published by then (up to Y−2), but ONS estimates only up to the origin year. Tested in `tests/test_new_homes.py`. | popnow is a nowcast: using records up to the date being estimated is the point of it. ONS anchors stay as in v0, so the comparison with v0 is fair. |
| 14 Dec 2026 | v1 model structure: an estate-fill term (homes completed 1–5 years earlier keep adding residents) was added, and the priors for that term and the new-build noise were tightened, after exploratory fits on origins 2017, 2020 and 2023 and a prior predictive check. Thresholds unchanged. | Recorded so readers know these choices were made after a first look at part of the back-test. |
| 14 Dec 2026 | v1 results: all must lines T1–T11 pass; H1 (98.3% against 99%) and H5 (3 of 9 origins above 97%) fail narrowly. v1 is therefore not the default yet (section 6.7). See `docs/v1_results.md`. | |
| 14 Dec 2026 | **T1 rule changed** from "beat own trend" to "beat the best v0 method in that district" (frozen, district growth, own trend, v0 Bayes). For Test Valley nothing changes (own trend was the best, 2.03%). For Brighton and Hove the must line becomes < 1.91% (frozen figure), which v1 fails. | Made **after** seeing the first Brighton and Hove results, at DV's request to fix the weak rule. It makes the test stricter, never looser, so it cannot flatter v1. |
| 14 Dec 2026 | Second district: Brighton and Hove (chosen by DV). Thresholds restated by a fixed rule in `scripts/run_v1.py` (section 6.6), written before the full run. v1 fails T2, T9, T11 and health checks H2, H3, H5 there; no EPC extract yet. | Results in `docs/v1_results.md` section 7. The rule "T1 = beat own trend" proved too weak where own trend is the worst baseline; changed in the row above. |
| 14 Dec 2026 | Brighton and Hove re-run with the EPC extract (VOA level + EPC timing as the main mode, as in Test Valley). Thresholds unchanged. v1 now fails T1, T2, T9 (passes T11); H2, H3, H5 still fail. | Results in `docs/v1_results.md` section 7b. |
| 14 Dec 2026 | GP registration layer added as a **candidate**, not the default: GP growth between April releases, blended with v1 by a weight chosen only from earlier origins. Test Valley: passes T1–T11 (1-year error 1.46%). Brighton and Hove: passes 10 of 11 (fails T9). The blend method and its weight grid were chosen after a first look at the GP back-test for both districts. | Not made the default because ONS builds its small-area estimates partly from GP data (H8), so the back-test flatters it, and because 2026 GP list cleaning would bias the live nowcast. See `docs/gp_layer.md`. |
| 14 Dec 2026 | **v1.1 model changes** to fix H1 and H5: residents per new home split into people per occupied home × share occupied in the completion year; noise tail weight estimated instead of fixed at 4; a year-level noise scale; tighter pooling prior on the LSOA noise scale (0.5 → 0.25). Thresholds unchanged. | Made **after** seeing H1 and H5 fail, so recorded here. Test Valley: T1–T11 still pass, H1 now passes, H5 fails at 2 of 9 origins (was 3). See `docs/v1_results.md` section 8. |
| 14 Dec 2026 | 2026 GP list cleaning modelled as a step break (size estimated against placebo years); GP-adjusted nowcast added as a **candidate** output. | GP can become the default only if v1 passes all health checks (6.7). It does not yet. See `docs/gp_layer.md`. |
| 14 Dec 2026 | **H5 kept strict** (each origin 85–97%, not the average over origins). Decided by DV after seeing v1.1 results. v1 and the GP layer stay candidates; the January 2027 shadow release is labelled as a candidate model. | Loosening a check after seeing a near miss would break rule 6.7 in spirit. |
| 14 Dec 2026 | **Delay summed out**: the certificate-to-residents delay becomes a whole number of months (0–11) with the same prior, summed out of the likelihood instead of sampled. Thresholds unchanged. | Made after seeing H2/H3 fail in Brighton and Hove (the delay posterior had separated peaks). Both districts now pass H2–H4; H5 fails at one origin in each. See `docs/v1_results.md` section 9. |
| 19 Dec 2026 | **EPC input filter** changed from `transaction_type` "new dwelling" to `report_type` 3 (SAP), on MHCLG's advice (EPC Register support, query MSD-150662, 18 Dec 2026). Model, priors and thresholds unchanged. | NB1 counts all SAP certificates and the transaction type is assessor-entered. Results: Test Valley 1.66% (11/11), Brighton 1.90% (9/11); H4 and H5 each fail at one origin in both districts. See `docs/v1_results.md` section 10. |
