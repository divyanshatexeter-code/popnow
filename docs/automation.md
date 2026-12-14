# Automation

Status: 14 December 2026 (shadow release added the same day).

## What runs by itself

| Workflow | When | What it does |
|---|---|---|
| `.github/workflows/ci.yml` | Every pull request and every push to `main` | Installs the pinned environment, runs the unit tests (`tests/`), then a quick end-to-end run of v1 (2 origins, fewer draws) and the GP layer on that run. |
| `.github/workflows/monthly.yml` | 06:00 UTC on the 3rd of each month, or by hand (Actions tab, "Run workflow") | Runs the two districts as parallel jobs. Each runs the tests, the full v1 back-test, a nowcast to the end of the month that has just ended and the GP layer (`scripts/run_gp_layer.py`), and saves `outputs/` as a downloadable artifact for 400 days. Brighton and Hove takes about 2.5 hours. A final job builds the monthly **shadow release** (`scripts/make_release.py`) and attaches it to a GitHub pre-release `shadow-YYYY-MM`, as a draft unless the variable `SHADOW_RELEASE_PUBLISH` is `true`. See [shadow_release.md](shadow_release.md). It does not change the code on `main`. |

The environment is pinned twice: `requirements.txt` lists the direct dependencies,
`requirements-lock.txt` every package (from `pip freeze`, Python 3.13).

## What still needs a person

The monthly run re-fits the model on the data committed to the repository. New data
does not arrive by itself yet:

| Input | How often it changes | Why it is manual for now |
|---|---|---|
| EPC new-dwelling certificates | Continuously | Bulk download and API need a GOV.UK One Login account. An API token could be stored as a repository secret later; the API search does not return the transaction type, so each certificate would need a separate call. |
| VOA council tax stock by build year | Once a year (September) | Open download, but the file layout can change between releases. |
| ONS small-area estimates | Once a year | Pulled through the Nomis API; the anchor year changes the back-test design. |
| NHS GP registrations by LSOA | Quarterly (Jan, Apr, Jul, Oct) | Open download (no login), but each release has its own URL and the boundary version changed in July 2024. `data/raw/gp_lsoa_apr_jul_2016_2026.csv` holds April and July 2016–2026 for both districts, summed over practices. |

When an input is refreshed, commit the new file and open a pull request: CI checks it,
and the next monthly run uses it. Months after the latest new-home record are
filled from each LSOA's last 12 months and labelled "extrapolated" in
`monthly_nowcast_district.csv`.
