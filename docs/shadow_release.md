# Monthly shadow release

Status: 14 December 2026. First scheduled release: **3 January 2027** (population at the end of December 2026).

## What it is

A *shadow* release is a monthly estimate published alongside official figures, not
instead of them, so that its record can be checked over time. Nothing depends on it.
The project plan asks for at least three to six monthly cycles (January to June 2027)
before anyone should judge the method on its live record.

Each release follows the template in `docs/specification.md` section 7. A preview built
from the committed outputs is in
[examples/shadow_release_preview_2026-12.md](examples/shadow_release_preview_2026-12.md).

| Template item (spec 7) | Where it appears in `release.md` |
|---|---|
| 1. Reference month and data vintage | Section 1 |
| 2. Population scope | Section 2 |
| 3. Central estimate by LSOA, zone and district | Section 3 (district and zones); `lsoa.csv` |
| 4. 90% range and risks not in the range | Section 3; section 4 |
| 5. Status of each month | Month table in section 3 |
| 6. Change since last month and its drivers | Section 3 |
| 7. Comparison with ONS and the previous release | Section 3 |
| 8. Data-quality flags | Section 3, per district |
| 9. Revisions log | Section 5; `revisions_log.csv` (cumulative) |
| 10. Relevance to per capita consumption and water planning | Section 6 |

## How it is made

1. `.github/workflows/monthly.yml` runs at 06:00 UTC on the 3rd of each month. The
   reference month is the month that has just ended.
2. Each district is fitted in its own job (`scripts/run_v1.py`, then
   `scripts/run_gp_layer.py`).
3. The `release` job collects both runs, downloads `release.json` and
   `revisions_log.csv` from the previous `shadow-*` release, and runs
   `scripts/make_release.py`. That script fits nothing: it only reads model outputs.
4. The result is attached to a GitHub **pre-release** tagged `shadow-YYYY-MM`
   (the month it is issued). Files: `release.md`, `release.json`,
   `district_monthly.csv`, `zones.csv`, `lsoa.csv`, `revisions_log.csv`.

If one district's run fails, the release still goes out and says which district is
missing. A re-run in the same month replaces that month's release.

### Draft or published

By default the release is created as a **draft**, visible only to the repository owner,
so it can be read before it goes public. To publish automatically each month, add a
repository variable `SHADOW_RELEASE_PUBLISH` = `true` (Settings → Secrets and variables →
Actions → Variables). A draft can be published by hand from the Releases page.

### Run it locally

```
python scripts/make_release.py --release 2027-01 --out releases/2027-01 \
    [--previous path/to/last/release]
```

## Revisions

Every month in the previous release is compared with the same month now. Any district
figure that moved by more than 0.5% (specification M2) is logged with its likely cause:
new ONS anchor, new EPC records, new VOA release, a code change, or a re-fit only. The
cause is worked out from the data vintages and commit recorded in `release.json`; it
says what changed, not how much each change contributed.

## Known limits of the release (14 Dec 2026)

- **Inputs are not refreshed automatically.** The monthly run re-fits on the data in the
  repository (see `docs/automation.md`). Unless new EPC records are committed, each new
  month's new homes are filled from the previous 12 months and flagged as such.
- **v1 is not yet the default model** under the specification: in Test Valley two
  model checks (H1, H5) narrowly fail; in Brighton and Hove three thresholds and three
  checks fail. Each release lists these flags.
- **GP registrations are shown, not used.** 2026 list cleaning would show Brighton
  falling by about 2.7%.
- Brighton and Hove has no water resource zone crosswalk yet, so it is reported as a
  district only.
- The "change since last month" drivers are described, not decomposed.
