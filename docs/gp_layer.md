# GP registration layer

Status: 14 December 2026. Code: `src/gp_layer.py`, `scripts/run_gp_layer.py`.
Data: `data/raw/gp_lsoa_apr_jul_2016_2026.csv`.

## In one paragraph

GP registrations by small area are published every quarter, months before ONS
publishes its estimates. Over 2016–2025, the change in GP registrations between two
April releases predicted the change in ONS household residents better than v1 did, in
both pilot districts. Blending it with v1 cut the one-year error in Test Valley from
1.69% to 1.46% and in Brighton and Hove from 1.92% to 1.67%. **The back-test flatters
this layer, because ONS builds its small-area estimates partly from the same GP data**
(see "Why the back-test flatters GP"). And in 2026 the NHS cleaned GP lists, which
removed patients who had left. In Brighton that shows up as a fall of about 2.7% in a
year. So the layer is reported next to v1. It does not replace v1 yet.

## Data

| Item | Detail |
|---|---|
| Source | NHS England Digital, "Patients Registered at a GP Practice", LSOA files (practice x LSOA, all persons) |
| Releases used | April and July of each year, 2016–2026 (22 files). Extract dates are the 1st of the month. |
| Boundaries | 2011 LSOAs to April 2024, 2021 LSOAs from July 2024 (both versions were published for July 2024) |
| Processing | Summed over practices for each LSOA. Done in the browser from the published zips; totals checked against the browser sums for every release. |
| Coverage | All 81 Test Valley and 165 Brighton and Hove LSOAs, every release |

Three Test Valley 2011 LSOAs were split in 2021. **Checked:** in the two July 2024 files,
each parent's count equals the sum of its children:

| 2011 parent | 2021 children |
|---|---|
| E01023199 | E01035450–E01035452 |
| E01023155 | E01035453–E01035457 |
| E01023201 | E01035458–E01035462 |

Before July 2024 the children take their parent's growth. **I infer** this understates
differences between the children, which are among the fastest-growing areas.

**Source says** the April 2016 file is a "tall" CSV and the others are zips. Column
names vary slightly between years (`Number of Patients`, `NUMBER_OF_PATIENTS`), and the
code handles both.

## Method

For origin year `o` and target year `T = o + h`:

    gp_ratio(T) = household residents at mid-year o (ONS, minus Census communal)
                  x GP patients (1 April T) / GP patients (1 April o)

April is the latest LSOA release before the 30 June decision date (specification H7),
so nothing is used that would not have existed at the time.

The blend is `v1_gp = w x gp_ratio + (1 - w) x v1`. The weight `w` is chosen separately
for each group (high-growth, established) and horizon, on a grid of 0 to 1. It is the
weight that would have minimised error on **earlier** origins whose target year has
passed by the current origin. At the first origin there is no history, so `w = 0`. The
90% interval is v1's interval moved by the change in the central estimate. That is a
simplification: the interval is not re-estimated.

## Results (back-test, origins 2016–2024)

Mean absolute percentage error, household residents by LSOA:

| District | Horizon | v1 | GP ratio alone | v1 + GP (blend) | best v0 |
|---|---|---|---|---|---|
| Test Valley | 1 year | 1.69 | 1.46 | **1.46** | 2.03 (own trend) |
| Test Valley | 3 years | 3.32 | **2.55** | 3.18 | 5.29 (frozen) |
| Brighton and Hove | 1 year | 1.92 | 1.72 | **1.67** | 1.91 (frozen) |
| Brighton and Hove | 3 years | 3.39 | 3.05 | 3.02 | 3.44 (frozen) |

Test Valley, against the specification thresholds (`outputs/v1/gp_thresholds.csv`):
the blend passes all 11, as v1 does. It improves high-growth error (2.99 to 2.51),
established error (1.29 to 1.14), the 90th percentile error (3.45 to 2.92) and high-growth
bias (−1.71 to +0.18). All-LSOA bias moves from −0.20 to +0.21 and coverage from 92.7% to
95.8%, still inside 85–97%.

Brighton and Hove (thresholds restated per specification 6.6, `outputs/v1_brighton_hove/gp_thresholds.csv`):
the blend passes 10 of 11, against 8 of 11 for v1. It newly passes T1 (1.67% against
the best v0's 1.91%) and T2 (high-growth 3.10% against ≤ 3.61%). T9 (median interval width
7.9% against ≤ 7.0%) still fails, because the blend keeps v1's interval width.

**Weak point:** at the 3-year horizon the blend is worse than GP alone in Test Valley
(3.18% against 2.55%) and level with it in Brighton (3.02% against 3.05%). The weight has too little history at 3 years (the first usable origin is
2019), so early origins fall back to v1.

## Why the back-test flatters GP

**Source says** (ONS, small area population estimates QMI): the estimates roll forward
from the census using "the change in the population recorded in the Personal
Demographics Service (based on GP registrations)", and are then constrained to local
authority totals.

**I infer:** the "truth" in the back-test is partly built from GP data. A method that
follows GP growth will look closer to ONS than it would to the real population. This is
the dependence the specification flags as H8. The gain over v1 is real as a way of
predicting the next ONS release. That is useful in itself, because ONS estimates are
what planners use. But it is not proof of a better estimate of actual residents.
Census 2031 is the only fully independent check.

## 2026 list cleaning as a step break (v1.1)

**Source says** (NHS England Digital): list-inflation work removed patients who no
longer live in the area during 2026. **Data says** [Run]: the fall is concentrated where
GP counts were furthest above ONS residents in 2025.

**Model [I infer].** For each LSOA, *excess* = (GP July 2025 − ONS mid-2025 residents) /
ONS mid-2025 residents, floored at 0. GP releases from 2026 on are treated as

    GP observed = GP true × (1 − k × excess)

k is estimated from the data as the slope of each LSOA's 2026 deviation from its own
three-year GP trend on its excess, minus the average slope in three "placebo" years
(2023–2025) with no cleaning drive. Releases from 2026 are then divided by
(1 − k × excess) (capped at a 50% correction). Code: `src/gp_layer.py`
(`list_cleaning_step`, `correct_for_cleaning`); a unit test checks that a known k is
recovered.

| | Test Valley | Brighton and Hove |
|---|---|---|
| Correlation of excess with 2026 deviation | −0.23 | −0.43 |
| Slope in 2026 / average placebo slope | −0.069 / −0.038 | −0.169 / −0.027 |
| k (cleaning per unit of excess) | 0.10 | 0.10 |
| GP change April 2025 → April 2026, raw | −0.14% | −2.12% |
| Same, after correction | +0.19% | −0.84% |
| For comparison: ONS change mid-2024 → mid-2025 | +0.39% | −0.31% |

**What this does and does not fix [I infer].** The correction removes most of the
artificial fall that tracks over-registration. It cannot remove cleaning that is not
related to the 2025 excess, so Brighton's corrected GP change is probably still too low.
The back-test cannot test the correction, because it covers origins up to 2024 and the
cleaning happened in 2026. It is an assumption checked only by its fit to one year.

**Live nowcast with GP** (`outputs/<district>/gp_nowcast_lsoa.csv`, `gp_summary.json`
under `nowcast`). v1's June 2026 level per LSOA is blended with the corrected GP ratio
using the weights chosen on all back-test origins; the December figure is v1's
December level times that blend ratio. The 90% range is v1's range moved by the same
amount, **not** re-estimated.

| December 2026, household residents (provisional) | Test Valley | Brighton and Hove |
|---|---|---|
| v1.1 alone | 134,700 | 277,600 |
| v1.1 + GP, cleaning corrected (90% range) | 134,600 (133,600–135,700) | 275,900 (274,700–277,200) |
| v1.1 + GP, raw GP (for comparison) | 134,400 | 273,900 |

Blend weights on GP (from all back-test origins): Test Valley 0.5 established, 0.7
high-growth (0.65 after the section 9 sampler fix); Brighton and Hove 0.6 and 0.85. Back-test one-year error of the blend on
v1.1: Test Valley 1.46% (11 of 11), Brighton and Hove 1.67% (10 of 11, T9 fails). Figures as of the delay fix in `docs/v1_results.md` section 9.

**Still a candidate, not the default.** Specification 6.7 makes GP the default only if
the v1 model under it passes all health checks; v1.1 still fails H5 (ranges slightly too
wide in-sample at 1 of 9 origins in each district). DV decided on 14 Dec 2026 to keep H5
strict. The H8 caveat (ONS estimates depend on GP data) also stands as a limitation.

## Known problems

- **Over-registration.** In 2025 GP counts exceed ONS total residents by about 1.5% in
  Test Valley and 14% in Brighton and Hove. In LSOAs near the universities the gap is
  much larger (E01016899: about 7,600 patients in July 2025). The ratio method uses only
  growth, so a stable over-count cancels. A changing over-count does not.
- **List cleaning in 2026.** Between July 2025 and July 2026, Brighton and Hove GP counts
  fell by 2.7% (median LSOA −2.0%; student areas −14% to −18%). Test Valley fell 0.1%.
  NHS England says list-inflation work removed 105,684 patients nationally between
  September and October 2026. Applied naively, 2026 GP growth would show Brighton's
  population falling. Since v1.1 the cleaning is modelled as a step (next section).
  `gp_latest.csv` still reports the raw movement so it can be watched.
- **District totals disagree.** From 2016 to 2021 Brighton GP counts rose 4.4% while ONS
  total residents fell 1.2%. GP growth tracks the pattern *within* the district better
  than its total.
- **Children of split LSOAs** use their parent's growth before July 2024 (see above).

## Next steps

1. Check the list-cleaning step against ONS mid-2026 when it is published (expected
   mid-2027). Until then the size of the step rests on one year of data.
2. Model GP as an observation with its own bias per LSOA inside the Bayesian model,
   instead of blending outputs.
3. Add January and October releases for quarterly timing.
