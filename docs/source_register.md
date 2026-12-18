# popnow source register: public substitutes

Checked: 14 December 2026. Test area: Test Valley (E07000093), 81 LSOAs (2021 boundaries).

This register covers the four public data sources that stand in for data popnow cannot use. Every entry keeps two things apart:

- **Source says**: read on the publisher's own page, or seen in the downloaded file.
- **I infer**: my reading of the evidence, not yet confirmed by the publisher.

A sample was pulled for Test Valley where access allowed it. The samples are in `data/samples/`.

## Summary

| Source | Exists? | LSOA level? | How often | Latest reference date | Access | Test Valley sample |
|---|---|---|---|---|---|---|
| NHS GP registrations | Yes | Yes | **Quarterly at LSOA** (monthly only at practice level) | 1 Oct 2026 | Open bulk zip, no login | Yes: 81/81 LSOAs, 136,749 patients |
| VOA council tax stock of properties | Yes | Yes | Annual | 31 Mar 2026 | Open bulk zip, no login | Yes: 81/81 LSOAs, 59,270 dwellings |
| EPC new-build lodgements | Yes | No. Has postcode and UPRN, so it can be mapped to LSOA | Continuous (each certificate has a lodgement date) | 26 Nov 2026 (latest lodgement in the export) | **Free GOV.UK One Login** for bulk CSV and API | Yes: 10,479 new homes, 2008–Nov 2026. **But the export appears to miss about half of new-build certificates since 2022** (see section 3) |
| Water resource zone boundaries | Yes | No. Polygons, overlaid on LSOAs | Revised irregularly (last revised 8 Oct 2025) | Valid from 1 Apr 2025 | Open download and OGC API, no login | Yes: 11 zones touch Test Valley. Area-share crosswalk built |

The brief was wrong on one point: **GP registrations are not monthly at LSOA level.** They are monthly by GP practice, but LSOA counts come only in the January, April, July and October releases.

---

## 1. NHS GP registrations by LSOA

| Field | Entry |
|---|---|
| Publisher | NHS England (NHS England Digital). Official statistics. |
| Dataset | Patients Registered at a GP Practice |
| URL | https://digital.nhs.uk/data-and-information/publications/statistical/patients-registered-at-a-gp-practice |
| Latest LSOA file | October 2026 release, "LSOA (all persons-females-males)" zip, 14 MB: https://files.digital.nhs.uk/BA/5E0F32/gp-reg-pat-prac-lsoa-male-female-Oct-26.zip |
| Geography | Rows are practice × LSOA × sex. Sum across practices to get LSOA totals. |
| Frequency | Monthly release. LSOA counts are quarterly. |
| Latest reference date | Snapshot at 1 Oct 2026, published 15 Oct 2026. The next LSOA file should be the January 2027 release. |
| Lag | About 2 weeks from snapshot to publication |
| Licence | The release page is labelled "Open data". **I infer** Open Government Licence v3.0. I did not find a licence statement on the release page itself, so this needs checking before redistribution. |
| Access | Direct bulk download of a zip of CSVs. No registration. |
| Role in popnow | Flow / timely signal (layer D). Validation of level, with a bias term. |
| Dependence | **I infer** this is not independent of ONS population estimates. ONS uses NHS registration data in its migration and admin-based estimates. Do not treat the two as independent evidence. |

**Source says**

- "Quarterly publications in January, April, July and October will include Lower Layer Super Output Area (LSOA) populations." (October 2026 release page)
- The November 2026 release has no LSOA file. This confirms the quarterly pattern.
- Data are "extracted each month as a snapshot in time from the Primary Care Registration database within the PDS (Personal Demographics Service) system."
- Patients fell by 105,684 in England between September and October 2026 "as a result of ongoing work to address patient list inflation". Over-registration is a known problem, and list-cleaning causes step changes.
- File columns: `PUBLICATION, EXTRACT_DATE, PRACTICE_CODE, PRACTICE_NAME, LSOA_CODE, SEX, NUMBER_OF_PATIENTS`.

**Seen in the downloaded file (1 Oct 2026)**

- England total across all rows: 63,011,552. That includes patients whose LSOA is recorded as `CLOSED` (32,576), `EMPTY` (59,590), Scottish or Northern Irish codes, and the placeholders `L99999999` and `M99999999`.
- Test Valley: all 81 LSOA 2021 codes present. **136,749** registered patients, spread across 249 practices. That includes practices outside the district: border patients are registered in neighbouring towns.
- Patients per council-tax dwelling (GP ÷ VOA, by LSOA) ranges from 1.66 to 2.92, median 2.28.

**I infer**

- The file uses 2021 LSOA codes, because all six 2021-only Test Valley codes (E01035450–E01035462) appear.
- 136,749 at Oct 2026 is about 0.6% above popnow v0's December 2026 nowcast (135,900, 90% range 134,100–137,900). That fits known GP over-coverage, but one comparison is not evidence of a stable bias. The bias needs estimating per LSOA over time.
- Test Valley residents registered at a Welsh practice would be missing, because this is an England publication. I expect the effect to be negligible here.
- List-cleaning drives (like October 2026) will look like population falls. The model needs a national adjustment term or a break flag.
- Quarterly LSOA data means monthly GP evidence at LSOA level must be interpolated, or monthly practice totals used as an extra signal.

Sample: `data/samples/gp_lsoa_testvalley_2026-10-01.csv` (all persons, summed over practices).

---

## 2. VOA council tax stock of properties by LSOA

| Field | Entry |
|---|---|
| Publisher | Valuation Office Agency (VOA). Official statistics. |
| Dataset | Council Tax: stock of properties, 2026 |
| URL | https://www.gov.uk/government/statistics/council-tax-stock-of-properties-2026 |
| Files used | `CTSOP_1_1.zip` (properties by council tax band, LSOA/MSOA/LA): https://assets.publishing.service.gov.uk/media/6ab25147a9c3d267bcccecc1/CTSOP_1_1.zip. Also available: CTSOP3.1 (build period, 91 MB) and CTSOP4.1 (property type, 70 MB), both at LSOA level. Not downloaded. |
| Geography | LSOA, MSOA, local authority, region, national |
| Frequency | Annual |
| Latest reference date | 31 March 2026, published 24 September 2026 (about 6 months' lag) |
| Licence | Open Government Licence v3.0 (gov.uk page) |
| Access | Direct bulk download. No registration. |
| Role in popnow | Property stock (layer B). Stand-in for connection counts. |
| Dependence | Built from VOA's own operational database. **I infer** it is linked to council tax records, so it is close to MHCLG council-tax-base figures and not fully independent of them. |

**Source says** (background information page)

- Counts are "rounded to the nearest 10", and counts below 5 are shown as `[c]`.
- A property is "a separate unit of living accommodation". The page does not say how empty homes or second homes are treated.
- LSOA is assigned by postcode using the February 2026 NSPL. About 0.04% of records could not be matched.
- "A time series covering 2025 onwards is planned for release at a later date." Property type and build period can be revised in back years, because VOA keeps only the latest attributes.

**Seen in the downloaded file**

- Columns: `geography, ba_code, ecode, area_name, band_a … band_i, all_properties`.
- Test Valley local authority total: 59,210. Sum of the 81 LSOA totals: 59,270. The 60 difference comes from rounding each LSOA to 10.
- 39 of 81 Test Valley LSOAs have at least one band cell shown as `[c]`. No LSOA's `all_properties` total is suppressed.

**I infer**

- Rounding to 10 means about ±5 dwellings of error per LSOA. That is about 0.7% for a typical 700-dwelling LSOA, so it should be modelled as measurement noise.
- Annual counts at 31 March cannot time new homes within the year. That is EPC's job.
- 59,270 dwellings (2026) against 54,713 Census households (2021) is not a like-for-like gap. It mixes five years of new building with empty and second homes. Do not read it as a vacancy rate.
- Year-on-year change by LSOA needs the 2025 release (or the promised time series) downloaded alongside this one.

Sample: `data/samples/voa_ctsop1_1_testvalley_2026-03-31.csv` (all bands).

---

## 3. EPC new-build lodgements

| Field | Entry |
|---|---|
| Publisher | Ministry of Housing, Communities and Local Government (MHCLG) |
| Service | Get energy performance of buildings data (beta). It replaced the Open Data Communities EPC platform in 2026. |
| URL | https://get-energy-performance-data.communities.gov.uk/ |
| Geography | Individual certificates with address, postcode, UPRN, local authority code and constituency. No LSOA field. |
| Frequency | Continuous register. Each record has `LODGEMENT_DATE` and `INSPECTION_DATE`. |
| Latest reference date | Not checked: the download needs a login. |
| Licence | Open Government Licence v3.0 for every field except the address fields. Address and postcode fields come under OS / Royal Mail terms, limited to energy-performance purposes. |
| Access | **Bulk CSV and API both need a free GOV.UK One Login account.** The API uses a bearer token and allows 6,000 requests per 5 minutes. |
| Role in popnow | Flow (layer D): timing of new homes. Domestic EPC `TRANSACTION_TYPE` = new dwelling. |
| Dependence | Independent of GP and VOA. Built from assessor lodgements. |

**Source says**

- "You will need to sign in or create an account with GOV.UK One Login to download bulk certificate data."
- Data dictionary: `TRANSACTION_TYPE` "States why the energy certificate was produced. This could be for a sale, rental, new build…". `LODGEMENT_DATE` is the date the certificate was added to the register. `UPRN` is included, and `UPRN_SOURCE` says whether the assessor entered it or it was address-matched later.
- The API search endpoint filters by postcode, UPRN, address, council (including "Test Valley"), constituency, rating and date range. **Its search results do not include transaction type.** To find new builds through the API you would have to fetch each certificate.
- "The register does not hold data for every domestic … building … This data should not be interpreted as a true representation of the whole of the building stock."
- Data from 2008 onwards. Lodged data cannot be altered.

**I infer**

- The workable route is a bulk CSV download for Test Valley (or all of England), filtered to new dwellings, then mapped to LSOA by UPRN (OS Open UPRN) or postcode (ONS postcode lookup).
- A new-build EPC is lodged around completion, before anyone moves in. It times the arrival of the dwelling, not the arrival of people, so the model still needs a completion-to-occupation delay.
- One home can have more than one new-build EPC (for example a re-lodged certificate). De-duplicate by UPRN.
- Fallback if the login route fails: MHCLG's live tables on energy performance of new dwellings give counts by local authority by quarter, with no login. That is only council level. Not checked in detail.

### Test Valley download (14 Dec 2026)

**How:** signed in with GOV.UK One Login. I used "Download selected" with these filters: domestic, Test Valley, January 2008 to November 2026, all ratings, no recommendations. The service emails a link that works for 7 days. The file is a 61 MB CSV with 59,697 certificates and 93 columns.

**Seen in the file**

- `transaction_type` is recorded with inconsistent capitals ("New dwelling" 8,900, "new dwelling" 1,914), so match it case-insensitively. That gives 10,814 new-dwelling certificates, all of them SAP (`report_type` 3).
- I de-duplicated by UPRN, or by address and postcode where UPRN is blank (174 certificates), keeping the first lodgement. That leaves **10,479 new homes**. 335 were repeat certificates for the same home.
- UPRN source: 8,583 entered by the assessor, 2,057 address-matched later, 174 blank.
- Inspection to lodgement: median 0 days, mean 16 days.
- Mapped to LSOA by postcode (ONS Postcode Directory, via postcodes.io): 10,462 fall in Test Valley's 81 LSOAs, 16 postcodes did not match, and 1 falls outside the district.
- New building is concentrated. The six 2021-only LSOAs (E01035450–E01035462, split from older ones because they grew) and E01023170/71 hold most of it. One LSOA (E01035457) has 1,182 new homes since 2008. 14 LSOAs have had 100 or more since 2016.

**Coverage problem: the export does not match MHCLG's own published counts**

MHCLG's live table NB1 (EPCs for new dwellings by local authority, to 30 Sep 2026) gives the count it publishes for Test Valley. The export, counting every new-dwelling certificate (not de-duplicated), compares like this:

| Year | Export (this download) | NB1 published | Export ÷ NB1 |
|---|---|---|---|
| 2016 | 933 | 508 | 1.84 |
| 2019 | 1,023 | 490 | 2.09 |
| 2020 | 716 | 498 | 1.44 |
| 2021 | 816 | 891 | 0.92 |
| 2022 | 387 | 486 | 0.80 |
| 2023 | 181 | 223 | 0.81 |
| 2024 | 221 | 355 | 0.62 |
| 2025 | 232 | 342 | 0.68 |
| 2026 (Jan–Sep) | 156 | 314 | 0.50 |

New-dwelling certificates in the export fall from about 70 a month in late 2021 to about 20 a month from mid-2022. NB1 shows no such drop.

**I infer**

- The two sources count different things before 2021. The export is roughly double NB1. NB1's notes say the register moved from a contractor to gov.uk on 20 September 2021, so earlier published counts may have been compiled differently. I have not confirmed this.
- From 2022 the export holds fewer new builds than MHCLG publishes, and the shortfall grows: about 50% in 2026. A likely cause is that certificates under the newer SAP 10.2 schema (Part L 2021, from June 2022) are missing from, or classed differently in, the bulk export. This is a guess to raise with MHCLG (mhclg.digital-services@communities.gov.uk), not a finding.
- **Do not use raw export counts as a new-homes series after 2021 until this is resolved.** For the back-test (2016–2025) the timing of new homes by LSOA is still useful, but the level needs scaling. NB1 by quarter or MHCLG net additional dwellings could anchor the district total.
- An EPC marks when a home is completed, not when people move in, so a completion-to-occupation delay is still needed.

### Brighton and Hove download (14 Dec 2026)

Same route and filters (domestic, Brighton and Hove, September 2008 to November 2026, all
ratings, no recommendations). 184 MB CSV, 170,752 certificates. 9,203 new-dwelling
certificates (8,079 "New dwelling", 1,124 "new dwelling"). 9,161 are SAP and 42 RdSAP.
After de-duplication, **8,764 new homes**, 8,670 of them mapped to 158 of the 165 LSOAs.

Compared with VOA build-year counts (district, by year):

| Year | 2014 | 2016 | 2018 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---|---|---|---|---|---|---|---|---|
| EPC export | 326 | 542 | 389 | 394 | 577 | 731 | 1,322 | 1,070 | 506 |
| VOA build year | 570 | 430 | 500 | 690 | 1,110 | 1,330 | 1,010 | 1,430 | 680 |
| Ratio | 0.57 | 1.26 | 0.78 | 0.57 | 0.52 | 0.55 | 1.31 | 0.75 | 0.74 |

**I infer**

- Brighton does not show Test Valley's collapse after 2022. Over 2012–2020 the totals
  agree (EPC 3,528, VOA 3,640), but the LSOA pattern agrees less well than in Test
  Valley (correlation 0.73 against 0.98). Brighton has many conversions and flats, where
  the year a home gets an EPC and the year VOA records it can differ.
- So the "Test Valley export is missing post-2022 certificates" finding is not
  universal. It may be specific to some developers or schemes. Not resolved.

Sample: `data/samples/epc_newbuild_lsoa_month_testvalley.csv` (count of de-duplicated new homes by LSOA and lodgement month). Address fields are not included, because they come under OS / Royal Mail terms.

### MHCLG answer and the switch to `report_type` 3 (18 Dec 2026)

**Source says** (EPC Register support, MHCLG, reply to query MSD-150662, 18 Dec 2026):
NB1 "counts the total number of certificates lodged that use the SAP methodology".
`transaction_type` "is a value submitted to the register by the energy assessor at the
time of lodgement, and will not necessarily be 'new dwelling' for every SAP certificate".
SAP assessments are the rows with `report_type` 3 (the data dictionary: "3: Standard
Assessment Procedure (SAP), used for new homes or conversions"). Even so, the bulk data
"will not necessarily exactly match the NB1 figures, as our regulations prevent us from
publishing data for certain EPCs", but MHCLG expects the differences to be much smaller.

**What I did.** Downloaded both districts again (same route; one CSV, 236 MB, 230,449
certificates, September 2008 to November 2026), kept every certificate with
`report_type` 3, de-duplicated by UPRN (or address and postcode), kept the first
lodgement, and mapped postcodes to 2021 LSOAs with postcodes.io. The raw file was then
deleted. New samples: `data/samples/epc_sap_lsoa_month_testvalley.csv` and
`..._brightonhove.csv`. Quarterly lodgement counts under each filter (not
de-duplicated, as NB1 counts lodgements): `data/samples/epc_lodgements_quarterly_by_filter.csv`.

| | Test Valley | Brighton and Hove |
|---|---|---|
| SAP certificates (`report_type` 3) | 11,494 | 9,868 |
| New homes after de-duplication | 11,134 | 9,383 |
| …of which `transaction_type` is not "new dwelling" | 660 (mostly "marketed sale", 565) | 684 (mostly "none of the above", 442) |
| Mapped to the district's LSOAs | 11,117 | 9,287 |
| Previous filter (`transaction_type`), mapped | 10,462 | 8,670 |

**Test Valley against NB1** (lodgements, not de-duplicated) [Run]:

| Year | SAP export | Old filter | NB1 published | SAP ÷ NB1 | Old ÷ NB1 |
|---|---|---|---|---|---|
| 2016 | 934 | 933 | 508 | 1.84 | 1.84 |
| 2019 | 1,037 | 1,023 | 490 | 2.12 | 2.09 |
| 2020 | 787 | 716 | 498 | 1.58 | 1.44 |
| 2021 | 921 | 816 | 891 | 1.03 | 0.92 |
| 2022 | 485 | 387 | 486 | **1.00** | 0.80 |
| 2023 | 260 | 181 | 223 | **1.17** | 0.81 |
| 2024 | 333 | 221 | 355 | 0.94 | 0.62 |
| 2025 | 281 | 232 | 342 | 0.82 | 0.68 |
| 2026 (Jan–Sep) | 174 | 156 | 314 | 0.55 | 0.50 |

**I infer:**
- The new filter closes the gap for 2022–2024: those certificates were in the bulk data
  all along, just not marked "new dwelling" by the assessor.
- **It does not close it for 2025–2026.** In 2026 the export still holds only about
  55% of what NB1 counts. MHCLG's explanation (some EPCs cannot be published by
  regulation) may cover this; I cannot tell from public data. This stays a known
  weakness; v1 still takes the *number* of new homes from VOA and only the timing from
  EPCs, and for the latest year it scales EPC by a VOA/EPC ratio, so a growing EPC
  shortfall would bias the latest months down.
- Before 2021 the export is about twice NB1 under either filter, so the old difference
  in how NB1 was compiled before the register moved (September 2021) still stands
  unexplained. It does not affect v1, which uses EPCs only for timing.

---

## 4. Water resource zone (WRZ) boundaries

| Field | Entry |
|---|---|
| Publisher | Environment Agency. Collated from boundaries supplied by water companies. |
| Dataset | Water Resource Zones |
| URL | https://environment.data.gov.uk/dataset/72a77500-d465-11e4-a8b3-f0def148f590 (also listed on data.gov.uk) |
| API | OGC API – Features: https://environment.data.gov.uk/geoservices/datasets/72a77500-d465-11e4-a8b3-f0def148f590/ogc/features/v1/collections/Water_Resource_Zones/items |
| Formats | Geodatabase, GeoJSON, GeoPackage, Shapefile, WMS, WFS, OGC API |
| Geography | 113 zone polygons, England (plus parts of Wales supplied by English companies). Stored in British National Grid. |
| Frequency | Revised irregularly. Created 1 Jan 2008, revised 8 Oct 2025, published 5 Dec 2025. Temporal extent from 1 Apr 2025. |
| Licence | Open Government Licence (EA dataset page). Attribution: "Contains Environment Agency information © Environment Agency and/or database rights. Some information used in this dataset is © water companies". The data.gov.uk mirror says "No Licence Provided". This conflicts with the EA page, but I'd follow the publisher's own page. |
| Access | Open. No registration. |
| Role in popnow | Spatial crosswalk (layer F): the target zones for water-planning output. |
| Dependence | None on the population sources |

**Source says** (EA usage guide, September 2025)

- The EA "made some manual adjustments to some of the water company supply boundaries" to remove gaps and overlaps. Every company reviewed and agreed to publication.
- The shapefiles "may not be identical to the shapefiles published online by water companies, other regulators or those available at the STREAM platform."
- Fields: `company_ty, rzcode, wccode, company, wrz_name, reg_group, shape_leng, shape_area, non_pot`.

**Seen in the API response**

- 113 zones nationally. A bounding-box query around Test Valley returns 11 zones from five suppliers.
- I overlaid 2021 LSOA boundaries (ONS, super-generalised, clipped) on the WRZ polygons with a 40×40 point sample per LSOA. Zone covering the largest share of each LSOA's area:

| Zone (code) | LSOAs where it is the largest share |
|---|---|
| Hamps Andover (SWSHAD) | 41 |
| Hamps Rural (SWSHRU) | 18 |
| Southampton East (SWSHSE) | 10 |
| Southampton West (SWSHSW) | 8 |
| Bournemouth (SWWBNM) | 2 |
| Hamps Winchester (SWSHWN) | 1 |
| Veolia Water Projects (VWPTDW) | 1 |

- 26 of 81 LSOAs are split, with less than 95% of their area in one zone. Small slivers also fall in Wessex, Hamps Kingsclere, Kennet Valley and SWOX.

**I infer**

- The WRZ layer is usable as is, so popnow does not need a proxy zone built from LSOAs.
- These shares are by **area**, on generalised boundaries. They are a first look, not the crosswalk. Rural LSOAs have most of their people in villages, so an area share can be far from a population share. Phase 3 should weight by address (OS Open UPRN points) and record each allocation's method.
- WRZ boundaries change between planning cycles. Record the version (revision 8 Oct 2025) with every output.

Sample: `data/samples/lsoa_wrz_area_share_testvalley.csv` (approximate area shares, 132 rows).

---

## Open items

1. **GP licence:** confirm the licence statement on NHS England Digital before committing raw GP extracts to the public repo. The Test Valley sample is an aggregate, so the risk is low.
2. **EPC:** explain the post-2021 gap between the bulk export and NB1 before using EPC counts as the new-homes layer. Ask MHCLG, and check another district to see if the same drop appears.
3. **VOA:** download the 2025 CTSOP release so dwelling change by LSOA can be computed.
4. **Crosswalk:** replace area shares with address-weighted shares (phase 3).
5. **GP cadence:** decide whether monthly practice-level totals add enough to justify modelling them, or whether quarterly LSOA counts are enough.

## How the samples were made

The container could not reach ONS, Nomis, NHS, gov.uk or EA hosts directly. Downloads ran in DV's Chrome (Claude in Chrome). Files were read in memory there, and only the Test Valley aggregates were copied out. Test Valley's LSOA list came from Nomis (NM_2021_1, geography 645923059TYPE151).
