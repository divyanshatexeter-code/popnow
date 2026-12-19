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
(93% coverage) and much narrower than v0's (median width 6.9% against 9.5%; 13.3%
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
| T4 | 90th percentile error, all | ≤ 4.50% | 3.45% | PASS | yes |
| T5 | Bias, high-growth | −2.0% to +2.0% | −1.70% | PASS | **no** (target ±1.0%) |
| T6 | Bias, all | −0.5% to +0.5% | −0.20% | PASS | — |
| T7 | 90% coverage, all | 85% to 97% | 92.7% | PASS | yes |
| T8 | 90% coverage, high-growth | ≥ 80% | 90.1% | PASS | yes |
| T9 | Median 90% width, all | ≤ 7.0% | 6.94% | PASS (only just) | **no** (target ≤ 5.0%) |
| T10 | Median 90% width, high-growth | ≤ 20% | 13.3% | PASS | **no** (target ≤ 12%) |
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
| v1 with VOA counts only, no EPC timing (sensitivity) | 1.79 | 1.34 | 3.28 | −1.4% |

![Back-test error by method](../outputs/v1/fig_v1_backtest.png)

Note: on household residents the v0 baselines move slightly from the
specification's figures (own trend 2.06% against 2.03%, high-growth 4.03% against
3.96%). The thresholds were not changed.

## 4. What v1 does not do well

0. **Runs are not bit-for-bit identical.** Sampling runs on 4 parallel chains; two
   full runs on 14 Dec 2026 differed by up to 0.5 percentage points in coverage and
   width, and by 0.01 in error. T9 (width 6.94% or 6.95% against a 7.0% limit) is
   close enough that a future run could fail it. [Run]

1. **Three years ahead in high-growth areas it still undercounts badly:** error
   6.97%, bias −5.4%. There is no must line for this, but it matters for planning.
   [Run]
2. **It does not beat own trend in every year.** In high-growth areas v1 wins in 6
   of 9 origins. It loses in 2016, 2018 and 2020 (`outputs/v1/backtest_by_origin.csv`).
   The 2020→2021 step is the worst (4.9% against 2.4%). [Run] **[I infer]** this is
   the Census 2021 rebasing: the 2021 estimates jump by 2,300 people across the
   district, far more than new building explains.
3. **EPC timing matters; the VOA level correction did not, in the back-test.**
   Dropping EPC and spreading VOA counts evenly over each year raises the error
   (1.79% all, 3.28% high-growth). Using raw EPC counts instead of VOA levels
   changes nothing. In Test Valley most building happened before the EPC gap opened in 2022,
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

## 7. Second district: Brighton and Hove (run 14 Dec 2026)

Chosen by DV on 14 Dec 2026 for contrast: a city of flats and students where
little new housing is built. Output: `outputs/v1_brighton_hove/`. Run with
`python scripts/run_v1.py --district brighton_hove`.

**Set-up differences [Run]:**
- 165 LSOAs. 15 are "high-growth" under the spec's definition. 8,500 communal
  residents at Census 2021 (Test Valley: 1,632); 8 LSOAs have more than 10% of their
  residents in communal establishments, mostly student halls.
- **No EPC extract yet** (it needs a GOV.UK One Login download). New homes come from
  VOA build-year counts alone, spread evenly across each year ("VOA-only" mode).
- Thresholds restated for this district (specification 6.6) by a fixed rule written
  into `scripts/run_v1.py` before the full run: T1 beat the best v0 method (originally
  "beat own trend", tightened after this run, see below); T2 and T3 beat the
  best v0 method by the same margin as in Test Valley; T4 the best v0 90th
  percentile error; T11 the frozen figure at 3 years. T5–T10 unchanged.

**Results, 1 year ahead [Run]:**

| Method | All 165 | Established (150) | High-growth (15) | Bias, all |
|---|---|---|---|---|
| Frozen figure | **1.91%** | **1.69%** | 4.09% | −0.1% |
| District growth | 1.95% | 1.74% | 4.05% | +0.1% |
| Own trend | 2.15% | 1.92% | 4.45% | +0.2% |
| v0 Bayes | 1.96% | 1.74% | 4.08% | −0.1% |
| **v1 (VOA-only new homes)** | 1.92% | 1.74% | **3.81%** | +0.4% |

| # | Check | Must (restated) | v1 | Result |
|---|---|---|---|---|
| T1 | Error, all | < 1.91% (best v0: frozen) | 1.925% | **FAIL** (passed the original rule, < 2.15%) |
| T2 | Error, high-growth | ≤ 3.60% | 3.81% | **FAIL** |
| T3 | Error, established | ≤ 1.78% | 1.74% | PASS |
| T4 | 90th percentile error | ≤ 3.74% | 3.70% | PASS |
| T5, T6 | Bias | ±2.0%, ±0.5% | +0.3%, +0.4% | PASS |
| T7, T8 | 90% coverage | 85–97%, ≥ 80% | 93.6%, 89.6% | PASS |
| T9 | Median 90% width, all | ≤ 7.0% | 7.9% | **FAIL** |
| T10 | Median 90% width, high-growth | ≤ 20% | 8.9% | PASS |
| T11 | Error, all, 3 years ahead | ≤ 3.44% | 3.47% | **FAIL** |

Health checks: **H2 and H3 fail** (R-hat up to 1.24 and bulk ESS down to 13 for the
2020 origin) and **H5 fails** in 4 of 9 origins. H1 passes. No divergences.

**What this says [I infer]:**
1. **In Brighton and Hove, a frozen figure is as good as anything.** Little is
   built, and v1 adds nothing on average (1.92% against 1.91%). The restated T1 rule
   ("beat own trend") is too weak here, because own trend is the worst baseline in
   this city. **The rule was changed on 14 Dec 2026, after seeing these results,
   to "beat the best v0 method" in each district.** The change only makes the test
   stricter: v1 now fails T1 here. Test Valley is unaffected.
2. **v1 helps a little where homes are built** (high-growth error 3.81% against
   4.05–4.45%), but not enough for T2.
3. **Without EPC timing, the delay cannot be estimated.** The sampler wanders
   (delay estimates 5–10 months across origins against 3 in Test Valley), which is
   what fails H2 and H3. An EPC extract for Brighton and Hove is the fix to try
   first.
4. **Student halls distort the truth series.** One LSOA's ONS estimate moves between
   4,092 and 5,342 people in successive years. Holding communal residents at the
   Census count pushes those swings into the household figure. Leaving out the 8
   student-heavy LSOAs lowers every method's error (v1 1.69%, frozen 1.66%) but does
   not change the ranking.
5. The years with the largest errors are 2020→2021 and 2024→2025 in high-growth
   areas, for every method.

**December 2026 (provisional) [Run]:** about 277,900 household residents (90% range
276,600 to 279,300), plus 8,500 communal residents held at Census 2021, about 286,400
in all. ONS's mid-2025 estimate for all usual residents was 284,170.

### 7b. Brighton and Hove rerun with EPC timing (14 Dec 2026, later the same day)

The EPC extract for Brighton and Hove was downloaded under DV's GOV.UK One Login
(8,764 new homes, see `docs/source_register.md`), and the district was re-run in the
same set-up as Test Valley: VOA level with EPC timing as the main mode, raw EPC and
VOA-only as sensitivities. The thresholds are the restated ones above, unchanged.

**Results, 1 year ahead [Run]:**

| Method | All 165 | Established | High-growth | Bias, all |
|---|---|---|---|---|
| Frozen figure (best v0) | 1.91% | 1.69% | 4.09% | −0.1% |
| v1, VOA-only (previous run) | 1.92% | 1.74% | 3.81% | +0.4% |
| **v1, VOA level + EPC timing** | 1.92% | 1.72% | 3.93% | +0.4% |
| v1, raw EPC | 1.91% | 1.71% | 3.96% | +0.3% |

| # | Must (restated) | v1 now | Result | Previous run |
|---|---|---|---|---|
| T1 | < 1.91% | 1.92% | **FAIL** | FAIL |
| T2 | ≤ 3.61% | 3.93% | **FAIL** | FAIL |
| T3 | ≤ 1.78% | 1.72% | PASS | PASS |
| T4 | ≤ 3.74% | 3.64% | PASS | PASS |
| T5, T6 | ±2.0%, ±0.5% | +0.5%, +0.4% | PASS | PASS |
| T7, T8 | 85–97%, ≥ 80% | 94.3%, 91.9% | PASS | PASS |
| T9 | ≤ 7.0% | 7.9% | **FAIL** | FAIL |
| T10 | ≤ 20% | 9.1% | PASS | PASS |
| T11 | ≤ 3.44% | 3.39% | PASS | FAIL |

(T2 is restated from the best v0 high-growth error, which moved slightly because v0
was re-run on the same truth: 3.61% against 3.60% before.)

Health: **H2 and H3 still fail** (R-hat up to 1.41, bulk ESS down to 8, in 2016, 2017,
2021 and 2022), and H5 fails. No divergences. The delay estimate still moves around
(1.5 to 7.8 months across origins, against about 3 in Test Valley).

**What this says [I infer]:**
1. **EPC timing did not rescue Brighton.** One-year error is unchanged, the 3-year
   error improves (3.39% against 3.47%, now passing T11), and the sampler problems
   remain. The earlier guess, that missing EPC timing caused the sampler problems, was
   wrong or at best incomplete. A likelier cause is that the new-homes signal is small
   against the noise in a city where little is built and student numbers swing, so
   `beta`, `gamma` and the delay are not separately identified.
2. **The GP layer is what helps here** (see `docs/gp_layer.md`): blended with v1 it
   brings one-year error to 1.67% and passes 10 of the 11 thresholds. Only T9 (interval
   width) still fails, because the blend keeps v1's interval width.

**December 2026 (provisional) [Run]:** about 277,600 household residents (90% range
276,200 to 278,900), plus 8,500 communal residents held at Census 2021, about 286,100
in all. The VOA-only run gave 277,900. The GP layer is not used in this figure.


## 8. Health-check fixes (v1.1, 14 Dec 2026)

v1 was not the default because two health checks failed narrowly: H1 (prior predictive)
and H5 (posterior predictive). Three model changes were made. All three were chosen
**after** seeing those failures and are logged in the specification change log.

| Change | Why | Effect |
|---|---|---|
| Residents per new home split into **people per occupied new home** (prior: Census 2021 people per household, 2.36 in Test Valley) **x share occupied in the completion year** (Beta(3, 2) prior, mean 0.6) | The old prior put Census household size straight onto every new home in its first year. In big building years (new homes up to a quarter of an LSOA's residents) that implied more than +40% growth in a year. The largest real jump in the data is +31.5%, and real first-year gains were about 1.0–1.7 people per home. Estates fill gradually, and the estate-fill term already covers later years. | H1 change check 98.3% → 99.2% (pass). The people-per-home check is now made on people per *occupied* home, as H1 is worded: 99.7%. |
| Tail weight of the noise **estimated from the data** (Gamma(2, 0.1) prior) instead of fixed at 4 | A fixed heavy tail made the 90% ranges too wide for typical LSOAs. The data choose about 30 degrees of freedom, close to normal. | In-sample coverage falls from 96–100% to 93–99% |
| **Year-level noise scale** and tighter pooling of the LSOA noise scale (prior on its spread 0.5 → 0.25) | Some years are noisier for every LSOA (for example the Census 2021 rebasing). The wide pooling prior also produced extreme noise scales in the prior check. | Year effects are small (spread about 0.15). Tighter pooling helps H1. |

**Test Valley results [Run]** (`outputs/v1/`):

| | v1 (before) | v1.1 |
|---|---|---|
| Error, all, 1 year | 1.69% | **1.68%** |
| Error, high-growth / established | 2.99% / 1.29% | 2.95% / 1.29% |
| 90% coverage, all | 92.7% | 91.6% |
| Median 90% width, all | 6.94% (T9 marginal) | **6.42%** |
| Error, 3 years | 3.32% | 3.30% |
| T1–T11 | all pass | all pass |
| H1 prior check | fail (98.3%) | **pass (99.2%)** |
| H2–H4 | pass | pass |
| H5 posterior check | fail in 3 of 9 origins | **fail in 2 of 9** (2016: 80 of 81 LSOAs inside, 2023: 79 of 81; at most 78 allowed). Average over origins 94.9% |

**What this says [I infer]:** the model is now sharper (narrower ranges, same accuracy),
and the prior is realistic. The ranges are still slightly too wide **in-sample**,
although out-of-sample coverage (91.6%) is right on target. Under specification 6.7, v1
is still not the default while H5 fails.

**Decision (DV, 14 Dec 2026): H5 stays strict**, judged at every origin, not on the
average. v1 and the GP layer stay candidates; the January 2027 shadow release is
labelled as a candidate model. Work continues on the in-sample ranges.

December 2026 (provisional): about **134,700** household residents (v1.1). With the GP
layer and the 2026 list cleaning modelled: about 134,600 (90% range 133,500 to 135,700).

**Brighton and Hove results [Run]** (`outputs/v1_brighton_hove/`, same v1.1 model,
restated thresholds unchanged):

| | v1 (section 7b) | v1.1 |
|---|---|---|
| Error, all, 1 year | 1.92% | 1.91% (T1 needs < 1.91%: **FAIL** by 0.002 points) |
| Error, high-growth / established | 3.93% / 1.72% | 3.90% (T2 **FAIL**) / 1.71% |
| 90% coverage, all | 94.3% | 92.1% |
| Median 90% width, all | 7.9% | 7.4% (T9 **FAIL**, limit 7.0%) |
| Error, 3 years | 3.39% | 3.37% (pass) |
| Thresholds passed | 8 of 11 | 8 of 11 |
| H1 prior check | pass | pass (99.5% change share, 99.2% people per home) |
| H2 R-hat / H3 ESS | fail (R-hat to 1.41) | **fail** (R-hat to 1.55, bulk ESS down to 7, at 2018, 2020, 2022, 2023) |
| H4 divergences | pass | **fail** (2 divergences at origin 2016) |
| H5 posterior check | fail | **pass** (91–97% at every origin) |

**What this says [I infer]:** v1.1 fixes the ranges in Brighton (H5 now passes and
ranges are narrower) but not the sampler. The new-homes terms are still not separately
identified in a city with little building, so Brighton stays a negative result for the
new-homes layer. The GP blend on v1.1 gives 1.68% one-year error and passes 10 of 11
thresholds (T9 still fails, as it keeps v1's width).

December 2026 (provisional) [Run]: v1.1 about **277,600** household residents (90%
range 276,400 to 278,900), plus 8,500 communal. With the GP layer and the 2026 list
cleaning modelled: about 275,800 (274,600 to 277,100). Without the cleaning correction
GP would give 273,800, so the correction matters here. These GP-adjusted figures are a
candidate output only.

## 9. Sampler fix: the delay summed out (14 Dec 2026, evening)

**Problem [Run].** In Brighton and Hove the sampler did not settle (H2, H3): R-hat up to
1.55 and effective sample size down to 7 at origins 2018, 2020, 2022 and 2023. Re-fitting
single origins showed why: the delay from energy certificate to residents counted had
two separate peaks (chains sat near 9.4 months or wandered around 6), and `beta`,
`gamma` and a few LSOA noise scales moved with it. With a few large, lumpy completions,
moving the delay by a month moves whole blocks of new homes from one year to the next,
so the likelihood is bumpy in the delay. NUTS cannot jump between such peaks.

**Fix.** The delay is now a whole number of months, 0 to 11, and is summed out of the
likelihood exactly (12 terms, prior weights from the same TruncatedNormal(3, 2) as
before) instead of being sampled. A delay for each posterior draw is then drawn from its
conditional weights, so the forecasts still carry delay uncertainty. The prior check (H1)
draws the delay from the same 12 weights. Fitting takes about 3 times longer.
Thresholds unchanged. Logged in the specification change log.

**Results [Run]:**

| | Test Valley before → after | Brighton and Hove before → after |
|---|---|---|
| Error, all, 1 year | 1.68% → 1.68% | 1.91% → **1.90%** (T1 now passes: < 1.91%) |
| Error, high-growth | 2.95% → 2.95% | 3.90% → 3.84% (T2 still fails, ≤ 3.61%) |
| Median 90% width | 6.42% → 6.40% | 7.38% → 7.42% (T9 still fails, ≤ 7.0%) |
| Thresholds passed | 11 of 11 | 8 → **9 of 11** |
| H1 prior check | pass | pass |
| H2 R-hat (max over origins) | pass | 1.55 → **1.008 (pass)** |
| H3 effective sample size (min) | pass | 7 → **1,056 (pass)** |
| H4 divergences | pass | 2 → **0 (pass)** |
| H5 in-sample coverage | fails 2016, 2023 → **fails 2016 only** (98.8%) | passed → **fails 2019 only** (98.2%) |
| Delay estimate | about 3 months | about 3 months at every origin (was 2 to 9) |

**What this says [I infer]:** the sampler problem was the delay, not a deeper failure of
the model in Brighton. With it fixed, all fitting checks pass in both districts, and
Brighton's 1-year error now edges under the frozen figure. That margin (0.01 points) is
far inside the noise, so the honest summary stays the same: where little is built, the
new-homes layer adds almost nothing. H5 now fails at exactly one origin in each district,
both by one LSOA too many inside the range (Test Valley 80 of 81, limit 78; Brighton 162
of 165, limit 160). Under DV's decision to keep H5 strict, v1 stays a candidate.

December 2026 (provisional) [Run]: Test Valley about 134,700 household residents (90%
range 133,700 to 135,800); Brighton and Hove about 277,600 (276,400 to 278,900).
GP-adjusted candidates: 134,600 and 275,900. GP blend back-test: 1.46% (11 of 11) and
1.67% (10 of 11).

## 10. New-home certificates filtered on `report_type` 3 (18–19 Dec 2026)

**Why.** MHCLG's EPC Register support answered our query (MSD-150662, 18 Dec 2026): the
published new-dwelling count (NB1) includes every certificate made with the SAP method,
and the `transaction_type` field we filtered on is typed in by the assessor and often
not "new dwelling". They advised counting rows with `report_type` 3. Both districts were
downloaded again and filtered that way (details and the NB1 comparison:
`docs/source_register.md`, section 3). Model, priors and thresholds unchanged.

**Effect on the input [Run]:** Test Valley 11,117 new homes mapped to LSOAs (was 10,462,
+6%); Brighton and Hove 9,287 (was 8,670, +7%). Most of the extra homes are from 2020 to
2024. Against NB1, Test Valley's export now matches for 2022–2023 but is still short for
2025 (82%) and 2026 (55%).

**Results [Run]:**

| | Test Valley before → after | Brighton and Hove before → after |
|---|---|---|
| Error, all, 1 year | 1.68% → **1.66%** | 1.90% → 1.90% |
| Error, high-growth, 1 year | 2.95% → **2.86%** | 3.84% → 3.82% (T2 fails, ≤ 3.60%) |
| Error, all, 3 years | 3.30% → 3.27% | 3.37% → 3.38% |
| Median 90% width | 6.40% → 6.42% | 7.42% → 7.41% (T9 fails) |
| Thresholds passed | 11 of 11 | 9 of 11 |
| H2, H3 (sampler) | pass | pass |
| H4 divergences | pass → **fail** (1, origin 2016) | pass → **fail** (2, origin 2016) |
| H5 in-sample coverage | fails at 2016 (98.8%) | fails at 2017 (97.6%; 2019 now passes) |
| GP blend, 1 year | 1.46% → 1.45% (11 of 11) | 1.67% → 1.67% (10 of 11) |

December 2026 (provisional): Test Valley about 134,700 household residents (90% range
133,600 to 135,800); Brighton and Hove about 277,600 (276,400 to 278,900). Both moved by
fewer than 50 people.

**What this says [I infer]:**
1. The better filter helps a little where homes are built (high-growth error down 0.09
   points in Test Valley) and changes nothing in Brighton. That is expected: v1 takes the
   number of new homes from VOA and only the timing from certificates, so extra
   certificates mostly sharpen timing.
2. The 2025–2026 shortfall against NB1 remains. For the latest year v1 scales
   certificates by a VOA/certificate ratio from the two previous years (now 0.90 in Test
   Valley, was 1.21), so if the shortfall keeps growing, the newest months could still be
   slightly low.
3. H4 and H5 each failed at one origin, with one or two divergent transitions or one
   LSOA over the coverage limit, and which origin fails moved with a 6% change in input.
   These checks sit on a knife edge; I did not re-run with other seeds to make them pass,
   because that would be choosing results. v1 stays a candidate under the strict H5 rule.

