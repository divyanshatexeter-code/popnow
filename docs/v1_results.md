# popnow v1: results for Test Valley

Run: 14 December 2026. Reproduce with `python scripts/run_v1.py` then
`python scripts/v1_figures.py` (about 15 minutes on 4 cores). All numbers below come
from `outputs/v1/`.

Labels used here, as in the specification:
- **[Source]** a publisher says it. **[Run]** this repository's v1 run produced it.
- **[I infer]** my reading, not checked by anyone else.

## 1. Headline

**v1 passes all 11 of the specification's "must" thresholds (section 6.3).** It
cuts the one-year error in the 19 high-growth areas from 4.0% (best v0 method, own
trend) to 3.0%, while established areas stay at 1.3%. Its 90% ranges are honest
(93% coverage) and much narrower than v0's (median width 7.0% against 9.5%; 13.2%
against 39% in high-growth areas). [Run]

**Two model health checks (section 6.4) narrowly fail**, so v1 is not yet the
default model (specification 6.7):
- **H1 prior predictive:** 98.3% of simulated annual LSOA changes fall between −15%
  and +40%; the check needs 99%. The cause is known: the prior centres residents per
  new home on the Census household size (2.36), which lets the two biggest building
  years in the data (E01035456 in 2013, E01035461 in 2016) jump by more than 40% in a
  year. The published estimates never show more than +31%. [Run]
- **H5 posterior predictive:** in 6 of 9 origins the share of LSOAs inside the
  one-step 90% range is between 85% and 97%. In 2016 it is 98.8%, in 2018 97.5% and
  in 2023 100%: the ranges are slightly too wide in those years, not too narrow. [Run]

Convergence (H2 R-hat ≤ 1.01, H3 ESS ≥ 400, H4 no divergences) passes for every fit.

## 2. What v1 adds

```
household residents this June = last June × (1 + background change)
                               + residents per new home × homes completed in the year (after a delay)
                               + estate-fill rate × homes completed 1-5 years earlier
                               + noise
```

| Part | Data | What the run found [Run] |
|---|---|---|
| Truth | ONS mid-year estimate minus Census 2021 communal residents (spec 2.1 option a) | 1,632 communal residents held fixed |
| New homes, timing | EPC new-dwelling certificates by LSOA and month (de-duplicated) | |
| New homes, level | VOA council tax stock by **build year** and LSOA (CTSOP 4.1, March 2026 release) | |
| Delay from certificate to residents counted | estimated | 2.8 to 3.0 months (posterior mean, each of the 9 origins) |
| Residents per new home in its first year | estimated | 1.10 to 1.19 |
| Estate-fill rate | estimated | 0.08 to 0.17 more residents per home per year, for 5 years (rising in later origins) |
| Background change in existing homes | estimated, partially pooled across LSOAs | slightly negative: about −0.25% a year in an exploratory fit (origin 2020) |

**Reading the parameters [I infer]:** a new home adds about 1.1 residents in its first
year and about 1.9 after five years. The first-year figure is lower than the Census
household size (2.36) for two likely reasons: some new residents moved from elsewhere
in the same LSOA, and ONS's own small-area method may pick up new estates gradually.
I have not tested either reason.

### Why VOA, not the EPC counts alone

The EPC export's coverage problem (source register, section 3) is real, but the
check against VOA changes the picture [Run, from the two files in `data/`]:

| Calendar year | EPC export (de-duplicated) | VOA homes by build year | MHCLG NB1 |
|---|---|---|---|
| 2016 | 906 | 770 | 508 |
| 2019 | 1,002 | 940 | 490 |
| 2021 | 807 | 1,030 | 891 |
| 2022 | 368 | 600 | 486 |
| 2023 | 177 | 280 | 223 |
| 2024 | 220 | 270 | 355 |
| 2025 | 228 | 270 | 342 |

- Up to 2021, the EPC export and VOA agree closely, year by year and LSOA by LSOA
  (correlation 0.98 across the 81 LSOAs, 2012–2025 totals). It is NB1 that is about
  half of both. [Run]
- From 2022 the EPC export falls below VOA by 20% to 40%. One LSOA (E01023171) has
  432 VOA homes since 2012 but only 94 EPCs, most of the gap in 2021–2024. [Run]
- So v1 takes **how many** homes from VOA and **when** from EPC. For years VOA has
  not published yet, EPC counts are scaled by the VOA/EPC ratio of the two latest
  published years (1.21 for the December 2026 nowcast). [Run]

## 3. Back-test against the specification (one year ahead unless stated)

Same design as v0: origins 2016–2024, all 81 LSOAs, truth = household residents.
The v0 methods were re-run on exactly the same truth.

| # | Check | Must | v1 | Result | Target met? |
|---|---|---|---|---|---|
| T1 | Error, all LSOAs | < 2.03% | 1.69% | PASS | yes (≤ 1.80%) |
| T2 | Error, high-growth | ≤ 3.50% | 2.99% | PASS | just (≤ 3.00%) |
| T3 | Error, established | ≤ 1.40% | 1.29% | PASS | just (≤ 1.30%) |
| T4 | 90th percentile error, all | ≤ 4.50% | 3.43% | PASS | yes |
| T5 | Bias, high-growth | −2.0% to +2.0% | −1.70% | PASS | **no** (target ±1.0%) |
| T6 | Bias, all | −0.5% to +0.5% | −0.20% | PASS | — |
| T7 | 90% coverage, all | 85% to 97% | 93.0% | PASS | yes |
| T8 | 90% coverage, high-growth | ≥ 80% | 90.6% | PASS | yes |
| T9 | Median 90% width, all | ≤ 7.0% | 6.95% | PASS (only just) | **no** (target ≤ 5.0%) |
| T10 | Median 90% width, high-growth | ≤ 20% | 13.2% | PASS | **no** (target ≤ 12%) |
| T11 | Error, all, 3 years ahead | ≤ 5.29% | 3.31% | PASS | yes |
| T12, T13 | Occupancy layer | unchanged from v0 | 5.69%, 86.4% | not re-tested | — |

Comparison on the same truth (mean absolute % error, 1 year ahead) [Run]:

| Method | All | Established (62) | High-growth (19) | Bias, high-growth |
|---|---|---|---|---|
| Frozen figure | 2.30 | 1.32 | 5.50 | −5.2% |
| District growth | 2.52 | 1.82 | 4.81 | −4.1% |
| Own trend | 2.06 | 1.45 | 4.03 | +2.7% |
| v0 Bayes | 2.30 | 1.34 | 5.44 | −5.1% |
| **v1** | **1.69** | **1.29** | **2.99** | **−1.7%** |
| v1 with raw EPC counts (sensitivity) | 1.69 | 1.29 | 2.98 | −1.7% |

![Back-test error by method](../outputs/v1/fig_v1_backtest.png)

Note: on household residents the v0 baselines move slightly from the
specification's figures (own trend 2.06% against 2.03%, high-growth 4.03% against
3.96%). The thresholds were not changed.

## 4. What v1 does not do well

0. **Runs are not bit-for-bit identical.** Sampling runs on 4 parallel chains; two
   full runs on 14 Dec 2026 differed by up to 0.5 percentage points in coverage and
   width, and by 0.01 in error. T9 (width 6.94% and 6.95% against a 7.0% limit) is
   close enough that a future run could fail it. [Run]

1. **Three years ahead in high-growth areas it still undercounts badly:** error
   6.97%, bias −5.4%. There is no must line for this, but it matters for planning.
   [Run]
2. **It does not beat own trend in every year.** In high-growth areas v1 wins in 6
   of 9 origins. It loses in 2016, 2018 and 2020 (`outputs/v1/backtest_by_origin.csv`).
   The 2020→2021 step is the worst (4.9% against 2.4%). [Run] **[I infer]** this is
   the Census 2021 rebasing: the 2021 estimates jump by 2,300 people across the
   district, far more than new building explains.
3. **The VOA level made no difference in the back-test.** The raw-EPC variant scores
   the same. In Test Valley most building happened before the EPC gap opened in 2022,
   so the back-test cannot show the value of the correction. It does change the
   recent level: the December 2026 nowcast uses about 21% more new homes than the
   raw EPC export. [Run]
4. **VOA build years are read from one release (March 2026).** A true real-time
   test would use each year's own release. Build-year counts can be revised (VOA
   background notes, see source register). The back-test is therefore slightly
   optimistic. [I infer]
5. **Model choices after a first look.** The estate-fill term and two tighter priors
   were added after exploratory fits on 3 origins (2017, 2020, 2023), before the full
   back-test was run. The thresholds were fixed before any of this. This is recorded
   in the specification change log.
6. **Communal residents are held at Census 2021.** Any new care home or student hall
   since then is missing from the total.
7. **GP registrations are not used yet.** They are the next layer (see section 6).

## 5. Monthly nowcast (provisional)

See `outputs/v1/monthly_nowcast_district.csv`,
`outputs/v1/lsoa_nowcast_2026-12.csv` and
`outputs/v1/proxy_zone_nowcast_2026-12.csv`. The central estimate is the mean of the
model draws, so LSOAs add up exactly to zones and the district.

![Monthly nowcast](../outputs/v1/fig_v1_monthly_nowcast.png)

- **December 2026: about 134,700 household residents (90% range 133,600 to
  135,900)**, plus 1,632 communal residents held at Census 2021, about 136,300 in
  all. v0 gave about 135,900 for all usual residents. [Run]
- Check against GP registrations (not a model input): at 1 October 2026, 136,749
  people living in Test Valley LSOAs were registered with a GP. v1's total for the
  end of October 2026 is about 136,300, so GP lists are about 0.3% higher. GP lists
  are known to over-count. One comparison is not evidence of a stable gap. [Run, and
  source register section 1]
- Anchor: ONS mid-2025 estimate (June 2025). July 2025 to July 2026 are
  *estimated*; August to December 2026 are *provisional*.
- New-home records run to November 2026. December 2026 uses each LSOA's average of
  the last 12 months.
- Proxy water resource zones give each LSOA whole to the zone covering most of its
  area (area shares, not address-weighted yet).

## 6. Next steps

1. Fix H1 and H5 before v1 becomes the default: a prior for residents per new home
   that keeps annual change within the plausible range, and a year-specific noise
   term for the 2021 rebasing.
2. Add GP registrations (quarterly at LSOA) as a timely check on the provisional
   months, with its own bias and lag. Historical quarterly files are needed for the
   back-test. ONS uses NHS registration data in its estimates, so the back-test
   with GP data is not fully independent (specification H8).
3. Run the second district.
