# popnow data dictionary

Status: draft, 14 December 2026. Covers the files in the repository today and the
planned monthly release table. Sources marked **[To verify]** have not been checked.

Conventions:
- `code` is always a 2021 LSOA code (for example `E01023165`).
- Percentages are stored as percentages (2.03 means 2.03%), except where a column is
  named `coverage`, which is a share between 0 and 1.
- "90% range" columns (`lo90`, `hi90`) are the 5th and 95th percentiles of the model's
  predictive draws.

---

## 1. Input: `data/raw/test_valley_lsoa.csv`

One row per LSOA in Test Valley (81 rows). Pulled from the Nomis API on 12 December 2026.
All counts are from ONS and published under the Open Government Licence.

| Column | Meaning | Source |
|---|---|---|
| `code` | 2021 LSOA code | ONS |
| `hhT` | Households, total | Census 2021 TS017 Household size (Nomis NM_2037_1) |
| `hh0` … `hh7` | Households with 0 to 7 usual residents | TS017 |
| `hh8` | Households with 8 or more usual residents | TS017 |
| `acc_Total` | Households, total, by accommodation type | Census 2021 TS044 Accommodation type (NM_2062_1) |
| `acc_Detached` | Detached house or bungalow | TS044 |
| `acc_Semidetache` | Semi-detached house or bungalow | TS044 |
| `acc_Terraced` | Terraced house or bungalow | TS044 |
| `acc_Inapurpose` | Flat in a purpose-built block of flats or tenement | TS044 |
| `acc_Partofaco` | Part of a converted or shared house, including bedsits | TS044 |
| `acc_Partofanot` | Part of another converted building | TS044 |
| `acc_Inacommerc` | In a commercial building | TS044 |
| `acc_Acaravanor` | Caravan or other mobile or temporary structure | TS044 |
| `res_TotalAllusu` | All usual residents | Census 2021 TS001 Residents by type (NM_2021_1) |
| `res_Livesinahou` | Usual residents living in a household | TS001 |
| `res_Livesinacom` | Usual residents living in a communal establishment | TS001 |
| `mye2011` … `mye2025` | ONS mid-year (30 June) population estimate, all usual residents (households and communal) | ONS small-area population estimates, 2021 LSOAs (NM_2014_1) |

Notes:
- Column names are cut-down versions of the Nomis category labels. Full labels:
  [To verify] against the Nomis metadata before the source register is written.
- `hhT` and `acc_Total` can differ by a household or so in the same LSOA (for example
  875 and 876 in `E01023165`). I infer this comes from ONS statistical disclosure
  control, which adjusts small counts, not from an error in the extract. [To verify]
- `mye*` includes communal residents; `res_Livesinahou` does not. See specification 2.1.
- In v0 the occupancy model groups the four flat categories into one "flat" type.

## 2. Outputs in `outputs/` (v0)

### `occupancy_cv.csv` — people per home, 10-fold cross-validation (one row per LSOA)

| Column | Meaning |
|---|---|
| `actual` | Census 2021 household residents |
| `pass1` | Prediction from one district-wide people-per-household ratio |
| `pass2` | Prediction from property-type ratios (Bayesian, pooled across the district) |
| `pass2_lo90`, `pass2_hi90` | 90% range for `pass2` |
| `pass1_err_pct`, `pass2_err_pct` | Signed % error, (prediction − actual) / actual × 100 |

### `occupancy_ratios.csv` — people per occupied home by property type

| Column | Meaning |
|---|---|
| `type` | detached, semi, terraced, flat, caravan |
| `households` | Households of that type in Test Valley |
| `pass2_mean`, `pass2_lo90`, `pass2_hi90` | Ratio and 90% range, type-only model |
| `pass3_mean`, `pass3_lo90`, `pass3_hi90` | Ratio and 90% range, type plus local LSOA effect |

### `occupancy_local_effects.csv` — how far each LSOA differs from its housing mix

| Column | Meaning |
|---|---|
| `households`, `hh_residents` | Census 2021 counts |
| `local_effect_pct`, `lo90`, `hi90` | Local effect on people per home, % and 90% range |
| `clearly_different` | True when the 90% range excludes zero |

### `backtest_detail.csv` — one row per LSOA, origin year and horizon

| Column | Meaning |
|---|---|
| `origin` | Last mid-year estimate the forecast was allowed to see (2016–2024) |
| `horizon` | Years ahead (1 or 3) |
| `actual` | ONS mid-year estimate for origin + horizon |
| `frozen` | Last known figure carried forward |
| `district` | Last figure × district-wide average growth over the previous 5 years |
| `own_trend` | Last figure × the LSOA's own average growth over the previous 5 years |
| `bayes` | Hierarchical Bayesian growth, median |
| `bayes_lo90`, `bayes_hi90` | 90% range for `bayes` |
| `*_ape` | Absolute % error for each method |

### `backtest_scores.csv` — summary by horizon

`*_ape_mean` is MAPE, `*_ape_p90` the 90th percentile error, `bayes_coverage90` the share
of LSOA-years whose truth fell inside the 90% range.

### `spec_baselines.csv` — baselines quoted in the specification

Written by `scripts/spec_baselines.py`. Same measures as `backtest_scores.csv`, split by
`group` (`high_growth`, `established`, `all`), plus `*_mean_signed_pct` (bias) and
`bayes_median_width90_pct` (median width of the 90% range as % of the truth). The row
with `group = occupancy_cv_pass2` holds the occupancy cross-validation MAPE and coverage.

### `monthly_nowcast_district.csv` — Test Valley total by month

| Column | Meaning |
|---|---|
| `month` | Reference month (YYYY-MM) |
| `district_median`, `district_lo90`, `district_hi90` | Estimate and 90% range, all usual residents |
| `status` | `published (mid-year)` or `provisional nowcast` |

### `lsoa_nowcast_dec2026.csv` — LSOA estimates for December 2026

`mid2025` (ONS anchor), `dec2026_median`, `dec2026_lo90`, `dec2026_hi90`.

### `frozen_since_2011.csv` — what a figure frozen at 2011 would miss

`district_gap` (people), `district_gap_pct`, `lsoas_off_by_10pct` by `year`.

### `summary.json`

Headline numbers from all of the above, written by `run_all.py`.

## 2a. v1 inputs (added 14 Dec 2026)

### `data/raw/voa_ctsop4_1_build_year_testvalley_2026-03-31.csv`
VOA Council Tax stock of properties, table CTSOP 4.1 (31 March 2026 release, published
24 Sep 2026, Open Government Licence). One row for the district (`E07000093`) and one
per 2021 LSOA (81). Pulled in Chrome on 14 Dec 2026; only Test Valley rows kept.

| Column | Meaning |
|---|---|
| `ecode` | 2021 LSOA code, or `E07000093` for the district |
| `bp_2009` … `bp_2026` | Properties by build year, all council tax bands. Rounded to the nearest 10 by VOA; `c` means 1–4 (suppressed). `bp_2026` covers January–March only. |
| `all_properties` | All properties at 31 March 2026 (matches `data/samples/voa_ctsop1_1_testvalley_2026-03-31.csv`) |

### `data/raw/brighton_hove_lsoa.csv` (second district)
Brighton and Hove (E06000043), 165 LSOAs, pulled from the Nomis API on 14 Dec 2026
(Nomis area 1778384937, LSOAs TYPE151). Column totals were checked against the API.
Same meaning as the Test Valley extract for the columns it shares: `hhT` (TS017),
`res_TotalAllusu`, `res_Livesinahou`, `res_Livesinacom` (TS001), `mye2011` …
`mye2025` (NM_2014_1). The TS044 accommodation-type columns are not included yet.

### `data/raw/voa_ctsop4_1_build_year_brightonhove_2026-03-31.csv`
Same layout as the Test Valley VOA file; district row `E06000043`, 165 LSOA rows.
Column totals were checked against the published file.

### `data/samples/epc_newbuild_lsoa_month_brightonhove.csv`
Same layout as the Test Valley file (`lsoa21cd`, `month`, `new_dwelling_epcs`). Built
14 Dec 2026 from the EPC bulk export for Brighton and Hove (September 2008 to November
2026): 170,752 certificates, 9,203 new-dwelling certificates (case-insensitive match),
8,764 homes after de-duplication by UPRN (or address and postcode where UPRN is blank),
8,670 mapped to 158 LSOAs by postcode (postcodes.io, ONS Postcode Directory). 94 had
postcodes that did not match (terminated or mistyped). No address fields are kept.

### `data/samples/epc_sap_lsoa_month_testvalley.csv` and `..._brightonhove.csv` (used by v1 from 18 Dec 2026)
Same layout (`lsoa21cd`, `month`, `new_dwelling_epcs`), but the certificates are those
with `report_type` 3 (SAP: new homes or conversions), as MHCLG advised on 18 Dec 2026,
instead of `transaction_type` "new dwelling". De-duplicated by UPRN (or address and
postcode), first lodgement kept, mapped by postcode (postcodes.io). Test Valley 11,117
homes in 71 LSOAs; Brighton and Hove 9,287 in 157 LSOAs. The `epc_newbuild_*` files
(old filter) are kept for comparison. See `docs/source_register.md` section 3.

### `data/samples/epc_lodgements_quarterly_by_filter.csv`
EPC lodgements (not de-duplicated) by `local_authority`, `quarter` (YYYY/Q) and
`measure`: `sap` (`report_type` 3), `tt_new` (`transaction_type` "new dwelling", any
case), `sap_not_tt` (SAP but not marked new dwelling). For comparison with MHCLG NB1.

### `data/raw/gp_lsoa_apr_jul_2016_2026.csv`
NHS England Digital GP registrations by LSOA, summed over practices, for the April and
July releases 2016–2026. Columns: `lsoa_code` (as published: 2011 LSOAs to April 2024,
2021 LSOAs from July 2024), `extract_date`, `gp_registered_all_persons`, `district`.
Includes the three Test Valley 2011 parent LSOAs that were split in 2021. See
`docs/gp_layer.md`.

### `data/raw/mhclg_nb1_testvalley_quarterly.csv`
MHCLG live table NB1 (EPCs for new domestic properties, by local authority and
quarter), Q4 2008 to Q3 2026. Kept for comparison only; v1 does not use it.

## 2b. v1 outputs in `outputs/v1/` (Test Valley) and `outputs/v1_brighton_hove/`

| File | Contents |
|---|---|
| `backtest_detail.csv` | One row per LSOA, origin and horizon: `actual` (household residents), `v1` and its `lo90`/`hi90`, the raw-EPC sensitivity, and the v0 methods re-run on the same truth |
| `backtest_scores.csv` | Error (`mape`), 90th percentile error, bias, coverage (%) and median width (%) by method, horizon and group |
| `thresholds.csv` | Each must line of specification 6.3 with the v1 value and PASS/FAIL |
| `model_health.csv` | Per origin: max R-hat, min bulk/tail ESS, divergences, posterior predictive share (H5), parameter means |
| `backtest_by_origin.csv` | v1 and own-trend error by origin year and group |
| `monthly_nowcast_district.csv` | District household residents by month: `household_central` (mean of draws), median, 90% range, `status`, whether new-home data were recorded or extrapolated, and the total with communal residents |
| `lsoa_nowcast_YYYY-MM.csv` | LSOA central estimate, median, 90% range, communal count, total, rounded figure |
| `proxy_zone_nowcast_YYYY-MM.csv` | Same for proxy water resource zones (each LSOA whole to the zone with the largest area share) |
| `summary.json` | Threshold results, health checks, prior predictive check and the latest month |
| `gp_backtest_detail.csv` | `backtest_detail.csv` plus `gp_ratio`, the blend weight `w_gp`, and the blend `v1_gp` with its interval |
| `gp_backtest_scores.csv` | Scores for `v1`, `gp_ratio`, `v1_gp` and the v0 methods |
| `gp_thresholds.csv` | T1–T11 for the blend and for v1, against the same thresholds |
| `gp_weights.csv` | Blend weight chosen at each origin, by group and horizon |
| `gp_latest.csv` | GP growth by LSOA from April and July 2025 to April and July 2026 |
| `gp_summary.json` | Headline errors and threshold counts for the GP layer ; since v1.1 also `nowcast`: list-cleaning size `k`, blend weights, v1 and GP-adjusted December totals |
| `lsoa_june2026_and_end.csv` | v1 central household residents per LSOA at June 2026 (`household_central`) and at the last nowcast month (`household_end_central`). Input to the GP-adjusted nowcast |
| `gp_nowcast_lsoa.csv` | Candidate GP-adjusted nowcast per LSOA: `group`, v1 at June and December, GP ratio and December blend with and without the 2026 list-cleaning correction, and the blend weight `w_gp` |

## 3. Planned: monthly release table (v1)

One row per area and reference month. Written to `releases/YYYY-MM/estimates.csv`.
Definitions follow `docs/specification.md`.

| Column | Type | Meaning |
|---|---|---|
| `release` | YYYY-MM | Month the release was produced |
| `ref_month` | YYYY-MM | Month the estimate refers to (population on its last day) |
| `area_type` | text | `lsoa`, `proxy_zone`, `district` |
| `area_code` | text | LSOA code, zone ID or district code |
| `population` | text | `household`, `communal` or `total` |
| `estimate` | number | Median, unrounded |
| `estimate_rounded` | number | Rounded to 10 (LSOA) or 100 (zone, district) |
| `lo90`, `hi90` | number | 90% range |
| `status` | text | `anchored`, `estimated` or `provisional` |
| `change_vs_prev_month` | number | People |
| `revision_vs_prev_release` | number | People; blank for a new month |
| `anchor_vintage` | text | ONS mid-year estimate used, for example `mid-2025` |
| `input_vintages` | text | Vintage of each input, for example `gp=2026-10;epc=2026-11` |
| `quality_flags` | text | Semicolon-separated codes, defined in the release notes |
| `model_version` | text | Git tag or commit of the model |

Planned inputs not yet in the repository (all **[To verify]** for availability, licence
and geography): NHS GP registrations by LSOA, VOA council tax stock of properties, EPC
new-build lodgements, OS Open UPRN, ONS postcode lookup, water resource zone boundaries.
Their columns will be added here when the source register (phase 2) confirms them.
