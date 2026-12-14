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
