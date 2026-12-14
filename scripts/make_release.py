"""Build a monthly shadow release from finished model runs.

A shadow release is a monthly estimate published alongside, not instead of, official
figures, so its record can be judged over time (project plan phase 6). This script only
reads outputs that the model has already written; it fits nothing.

    python scripts/make_release.py --release 2027-01 --out releases/2027-01 \
        [--previous path/to/previous/release] [--outputs outputs]

Reads, for each district found:
    <outputs>/<dir>/summary.json, monthly_nowcast_district.csv,
    proxy_zone_nowcast_<month>.csv, lsoa_nowcast_<month>.csv, model_health.csv,
    gp_summary.json (optional)
and the committed input data, to state its vintage.

Writes into --out:
    release.md            the release note (template: specification section 7)
    release.json          machine-readable summary, read by the next release
    district_monthly.csv  every month since the anchor, with its status
    zones.csv             proxy water resource zones (Test Valley only so far)
    lsoa.csv              every LSOA, central estimate and 90% range
    revisions_log.csv     all revisions over 0.5% at district level, cumulative
"""
import argparse
import json
import os
import subprocess
from datetime import date

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

DISTRICTS = {
    "test_valley": dict(name="Test Valley", out="v1", data="data/raw/test_valley_lsoa.csv",
                        epc="data/samples/epc_newbuild_lsoa_month_testvalley.csv"),
    "brighton_hove": dict(name="Brighton and Hove", out="v1_brighton_hove",
                          data="data/raw/brighton_hove_lsoa.csv",
                          epc="data/samples/epc_newbuild_lsoa_month_brightonhove.csv"),
}
REVISION_FLAG_PCT = 0.5  # specification M2

# Specification section 8: risks the 90% ranges do not include.
UNMODELLED = [
    "error in the ONS small-area estimates used as the starting point (anchor);",
    "changes in communal populations (care homes, halls, prisons) since Census 2021, "
    "which are held at the Census count;",
    "coding and boundary errors in public address and lookup files;",
    "differences in definition between sources (for example, GP list size against usual residents);",
    "any dependence between sources that has not been fully removed "
    "(ONS builds its estimates partly from GP registrations).",
]


def r(x, step):
    """Round to the nearest `step` (specification section 2: 10 for LSOAs, 100 above)."""
    return int(round(float(x) / step) * step)


def fmt(x, step=100):
    return f"{r(x, step):,}"


def git_commit():
    sha = os.environ.get("GITHUB_SHA")
    if sha:
        return sha
    try:
        return subprocess.check_output(["git", "-C", ROOT, "rev-parse", "HEAD"], text=True).strip()
    except Exception:  # noqa: BLE001 - not a git checkout
        return "unknown"


def load_district(key, outputs):
    cfg = DISTRICTS[key]
    d = os.path.join(outputs, cfg["out"])
    if not os.path.exists(os.path.join(d, "summary.json")):
        return None
    s = json.load(open(os.path.join(d, "summary.json")))
    month = s["nowcast"]["month"]
    monthly = pd.read_csv(os.path.join(d, "monthly_nowcast_district.csv"))
    zones = pd.read_csv(os.path.join(d, f"proxy_zone_nowcast_{month}.csv"))
    lsoa = pd.read_csv(os.path.join(d, f"lsoa_nowcast_{month}.csv"))
    health = pd.read_csv(os.path.join(d, "model_health.csv"))
    gp_path = os.path.join(d, "gp_summary.json")
    gp = json.load(open(gp_path)) if os.path.exists(gp_path) else None
    raw = pd.read_csv(os.path.join(ROOT, cfg["data"]))
    anchor_year = max(int(c[3:]) for c in raw.columns if c.startswith("mye"))
    epc = pd.read_csv(os.path.join(ROOT, cfg["epc"]))
    epc_by_month = epc.groupby("month").new_dwelling_epcs.sum()
    return dict(key=key, name=cfg["name"], summary=s, month=month, monthly=monthly, zones=zones,
                lsoa=lsoa, health=health, gp=gp, anchor_year=anchor_year,
                ons_total_anchor=float(raw[f"mye{anchor_year}"].sum()),
                communal=float(raw["res_Livesinacom"].sum()), epc_by_month=epc_by_month)


def status_word(row):
    return {"anchored": "anchored (ONS mid-year estimate)", "estimated": "estimated",
            "provisional": "**provisional**"}.get(row, row)


def flags_for(D):
    """Data-quality flags. Each says where it comes from."""
    s, out = D["summary"], []
    if s.get("run") != "full":
        out.append("This is a quick run (fewer draws, 2 back-test origins). Not a real release.")
    if not s.get("all_must_pass", False):
        failed = [t["id"] for t in s["thresholds"] if t["result"] != "PASS"]
        out.append(f"The model fails pass/fail thresholds {', '.join(failed)} in its back-test "
                   "(specification section 6), so this estimate is not yet one the project would "
                   "stand behind as a default.")
    hp = dict(s.get("health_all_pass", {}))
    pp = s.get("prior_predictive")
    if pp:  # H1: at least 99% of prior draws inside the plausible bands
        hp["H1_prior"] = pp["beta_share_1_to_4"] >= 0.99 and pp["change_share_m15_p40"] >= 0.99
    bad = sorted(k.split("_")[0] for k, v in hp.items() if not v)
    if bad:
        out.append(f"Model health checks {', '.join(bad)} fail in the back-test "
                   "(model_health.csv). The ranges may be less reliable than stated.")
    nh = s["nowcast_fit_health"]
    if nh["max_rhat"] > 1.01 or min(nh["min_ess_bulk"], nh["min_ess_tail"]) < 400:
        out.append(f"The sampler for this month's fit did not fully settle (max R-hat "
                   f"{nh['max_rhat']:.3f}, min effective sample size "
                   f"{min(nh['min_ess_bulk'], nh['min_ess_tail']):.0f}; targets 1.01 and 400).")
    ex = D["monthly"][D["monthly"].new_homes_data != "recorded"].month.tolist()
    if ex:
        out.append(f"No new-home records yet for {', '.join(ex)}: new homes there are filled "
                   "from each LSOA's last 12 months.")
    if D["key"] == "test_valley":
        out.append("The EPC bulk download holds fewer new-build certificates since 2022 than "
                   "MHCLG publishes (about half in 2026). v1 takes the number of new homes from "
                   "VOA council tax records and only the timing from EPCs "
                   "(docs/source_register.md, section 3). Query open with MHCLG.")
    if D["zones"].rzcode.eq("none").all():
        out.append("No water resource zone crosswalk for this district yet: district figures only.")
    gp = D["gp"]
    if gp:
        g = gp["gp_district_total_2021_lsoas"]
        ch = (g["jul2026"] / g["jul2025"] - 1) * 100
        out.append(f"GP registrations (not used in this estimate) changed by {ch:+.1f}% between "
                   f"July 2025 and July 2026 ({fmt(g['jul2025'])} to {fmt(g['jul2026'])}, NHS "
                   "England Digital). NHS list cleaning in 2026 makes this an unreliable guide "
                   "to real change (docs/gp_layer.md).")
    return out


def revisions(D, prev, release_id):
    """Compare every month in both releases; log district revisions over 0.5% (M2)."""
    if not prev:
        return []
    old = prev.get("districts", {}).get(D["key"])
    if not old:
        return []
    old_m = {m["month"]: m for m in old["months"]}
    rows = []
    for _, m in D["monthly"].iterrows():
        o = old_m.get(m.month)
        if not o:
            continue
        pct = (m.household_central / o["household_central"] - 1) * 100
        if abs(pct) <= REVISION_FLAG_PCT:
            continue
        causes = []
        if old.get("anchor_year") != D["anchor_year"]:
            causes.append(f"new ONS anchor (mid-{D['anchor_year']})")
        if old.get("epc_last_month") != D["summary"]["nowcast"]["epc_last_month"]:
            causes.append("new EPC records")
        if old.get("voa_last_year") != D["summary"]["nowcast"]["voa_last_year"]:
            causes.append("new VOA build-year release")
        if prev.get("commit") != git_commit():
            causes.append("code changed since last release (check the commit log)")
        rows.append(dict(release=release_id, previous_release=prev["release"], district=D["name"],
                         month=m.month, previous=r(o["household_central"], 100),
                         now=r(m.household_central, 100), change_pct=round(pct, 2),
                         cause="; ".join(causes) or "re-fit only (sampling and new month added)"))
    return rows


def district_section(D, prev, release_id):
    s, m = D["summary"], D["monthly"]
    last, before = m.iloc[-1], m.iloc[-2]
    month = pd.Period(D["month"], "M")
    L = [f"### {D['name']}", ""]

    # 3-4 Central estimate and range
    L += [f"**Household residents at the end of {month.strftime('%B %Y')}: about "
          f"{fmt(last.household_central)}** (90% range {fmt(last.household_lo90)} to "
          f"{fmt(last.household_hi90)}). Status: {status_word(last.status)}.", "",
          f"Plus {fmt(D['communal'])} people in communal establishments, held at the Census 2021 "
          f"count (TS001), so about {fmt(last.household_central + D['communal'])} usual residents "
          "in all.", ""]

    z = D["zones"][D["zones"].rzcode != "none"]
    if len(z):
        L += ["Proxy water resource zones (whole LSOAs, each placed in the zone covering most of "
              "its area; Environment Agency WRZ boundaries, OGL):", "",
              "| Zone | LSOAs | Household residents | 90% range |", "|---|---|---|---|"]
        for _, q in z.iterrows():
            L.append(f"| {q.wrz_name} ({q.rzcode}) | {q.n_lsoas} | {fmt(q.household_central)} | "
                     f"{fmt(q.household_lo90)} to {fmt(q.household_hi90)} |")
        L.append("")

    # 6 Change since last month and drivers
    ch = last.household_central - before.household_central
    epc_last = pd.Period(s["nowcast"]["epc_last_month"], "M")

    def epc_count(p):
        return (f"{int(D['epc_by_month'].get(str(p), 0))} in {p.strftime('%B')}" if p <= epc_last
                else f"not yet available for {p.strftime('%B')}")
    delay = D["health"].delay_mean.iloc[-1] if "delay_mean" in D["health"] else float("nan")
    L += ["**Change since last month:** about "
          f"{r(ch, 10):+,} (from {fmt(before.household_central)} at the end of "
          f"{pd.Period(before.month, 'M').strftime('%B %Y')}). Drivers: the model adds each "
          "LSOA's background trend plus residents of new homes, which arrive about "
          f"{delay:.0f} months after the home's energy certificate (estimated delay). "
          f"New-build certificates lodged: {epc_count(month)}, {epc_count(month - 1)} "
          "(EPC extract in data/samples/). The model does not "
          "yet split the change into these parts exactly.", ""]

    # 7 Comparison with ONS and with the previous release
    anchor = m.iloc[0]
    gap = (last.household_central / anchor.household_central - 1) * 100
    L += [f"**Against ONS:** the latest ONS small-area estimate is for 30 June {D['anchor_year']}: "
          f"{fmt(D['ons_total_anchor'])} usual residents, or {fmt(anchor.household_central)} in "
          f"households after taking off the Census communal count. This release is {gap:+.1f}% "
          "above that household figure.", ""]
    old = (prev or {}).get("districts", {}).get(D["key"]) if prev else None
    if old:
        om = {x["month"]: x for x in old["months"]}
        same = om.get(before.month)
        if same:
            d = (before.household_central / same["household_central"] - 1) * 100
            L += [f"**Against the previous release ({prev['release']}):** "
                  f"{pd.Period(before.month, 'M').strftime('%B %Y')} was "
                  f"{fmt(same['household_central'])}, now {fmt(before.household_central)} "
                  f"({d:+.2f}%).", ""]
    else:
        L += ["**Against the previous release:** none, this is the first.", ""]

    # 5 Status of each month
    L += ["| Month (end of) | Household residents | 90% range | Status | New-home data |",
          "|---|---|---|---|---|"]
    for _, q in m.iterrows():
        L.append(f"| {pd.Period(q.month, 'M').strftime('%b %Y')} | {fmt(q.household_central)} | "
                 f"{fmt(q.household_lo90)} to {fmt(q.household_hi90)} | {q.status} | "
                 f"{q.new_homes_data} |")
    L.append("")

    # 8 Data-quality flags
    L += ["**Data-quality flags:**", ""] + [f"- {f}" for f in flags_for(D)] + [""]

    # Back-test record, so readers can judge the range
    t = {x["id"]: x for x in s["thresholds"]}
    npass = sum(x["result"] == "PASS" for x in s["thresholds"])
    L += [f"**Track record (back-test 2016–2025, one year ahead):** average error "
          f"{t['T1']['v1']:.2f}%, 90% ranges contained the truth {t['T7']['v1']:.0f}% of the "
          f"time; {npass} of {len(s['thresholds'])} pass/fail thresholds met.", ""]
    return L


def build(release_id, outputs, prev, out_dir):
    Ds = [d for d in (load_district(k, outputs) for k in DISTRICTS) if d]
    if not Ds:
        raise SystemExit(f"No finished model runs found under {outputs}")
    os.makedirs(out_dir, exist_ok=True)
    ref = pd.Period(Ds[0]["month"], "M")
    commit = git_commit()
    is_quick = any(d["summary"].get("run") != "full" for d in Ds)

    rev_rows = []
    if prev and os.path.exists(prev.get("_dir", "") + "/revisions_log.csv"):
        rev_rows = pd.read_csv(prev["_dir"] + "/revisions_log.csv").to_dict("records")
    new_rev = sum((revisions(d, prev, release_id) for d in Ds), [])
    rev_rows += new_rev

    L = [f"# popnow shadow release {release_id}: population at the end of {ref.strftime('%B %Y')}",
         ""]
    if is_quick:
        L += ["> **TEST BUILD from a quick run. Not a release.**", ""]
    L += ["> A *shadow* release: an experimental monthly estimate published alongside official "
          "figures so that its record can be checked over time. It is not an official statistic "
          "and is not used for any decision. Built only from public data.", "",
          "## 1. Reference month and data vintage", "",
          f"- Reference date: last day of {ref.strftime('%B %Y')}. Released {release_id} "
          f"(built {date.today().isoformat()}).",
          f"- Model: popnow v1 (new-homes layer), code commit `{commit[:7]}`."]
    d0 = Ds[0]["summary"]["nowcast"]
    L += [f"- ONS small-area population estimates: mid-{Ds[0]['anchor_year']} (anchor).",
          f"- EPC new-build certificates: lodged up to {d0['epc_last_month']} "
          "(MHCLG, Get energy performance of buildings data).",
          f"- VOA council tax stock by build year: published to build year {d0['voa_last_year']} "
          "(CTSOP 4.1, 31 March 2026).",
          "- Census 2021: TS001, TS044, TS017 (ONS via Nomis).",
          "- GP registrations: shown for comparison only, not used in the estimate.", "",
          "## 2. What is counted", "",
          "Usual residents living in households, at the end of the month, by 2021 LSOA, proxy "
          "water resource zone and district. People in communal establishments are shown "
          "separately. Visitors and second-home stays are excluded. Figures are rounded to the "
          "nearest 100 (10 for LSOAs); unrounded values are in the CSV files. The latest 5 "
          "months are **provisional** and will be revised (docs/specification.md, sections 2 "
          "and 4).", "",
          "## 3. Estimates", ""]
    for D in Ds:
        L += district_section(D, prev, release_id)
    missing = [DISTRICTS[k]["name"] for k in DISTRICTS if k not in {d["key"] for d in Ds}]
    if missing:
        L += [f"**Not in this release:** {', '.join(missing)} (model run did not finish).", ""]

    L += ["## 4. What the ranges do not include", "",
          "The 90% ranges cover only the uncertainty the model includes. They leave out:", ""]
    L += [f"- {u}" for u in UNMODELLED] + [""]

    L += ["## 5. Revisions log", ""]
    if new_rev:
        L += ["| District | Month | Previous | Now | Change | Cause |", "|---|---|---|---|---|---|"]
        for x in new_rev:
            L.append(f"| {x['district']} | {x['month']} | {x['previous']:,} | {x['now']:,} | "
                     f"{x['change_pct']:+.2f}% | {x['cause']} |")
        L.append("")
    elif prev:
        L += [f"No district figure moved by more than {REVISION_FLAG_PCT}% since release "
              f"{prev['release']}.", ""]
    else:
        L += ["First release, nothing to revise yet. From the next release, every district "
              f"revision over {REVISION_FLAG_PCT}% is listed here with its cause.", ""]
    L += ["Full history: `revisions_log.csv` in the release files.", ""]

    L += ["## 6. What this means for water planning", ""]
    for D in Ds:
        m = D["monthly"]
        gap = (m.iloc[-1].household_central / m.iloc[0].household_central - 1) * 100
        L.append(f"- {D['name']}: if a household population figure had been frozen at 30 June "
                 f"{D['anchor_year']}, it would now be about {gap:.1f}% too low, so per capita "
                 f"consumption worked out on it would read about {gap:.1f}% too high (simple "
                 "arithmetic on this release, not a measured consumption figure).")
    L += ["- The proxy zones are groups of whole LSOAs, not the companies' own zone "
          "definitions. They show the method, not a figure to use in a water resources plan.",
          "", "---", "",
          "Method and pass/fail rules: docs/specification.md. Results: docs/v1_results.md. "
          "Sources: docs/source_register.md. How this release is made: docs/shadow_release.md.",
          ""]
    open(os.path.join(out_dir, "release.md"), "w").write("\n".join(L))

    # Machine-readable files
    pd.concat([d["monthly"].assign(district=d["name"]) for d in Ds]).to_csv(
        os.path.join(out_dir, "district_monthly.csv"), index=False)
    pd.concat([d["zones"].assign(district=d["name"]) for d in Ds]).to_csv(
        os.path.join(out_dir, "zones.csv"), index=False)
    pd.concat([d["lsoa"].assign(district=d["name"]) for d in Ds]).to_csv(
        os.path.join(out_dir, "lsoa.csv"), index=False)
    pd.DataFrame(rev_rows, columns=["release", "previous_release", "district", "month", "previous",
                                    "now", "change_pct", "cause"]).to_csv(
        os.path.join(out_dir, "revisions_log.csv"), index=False)
    meta = dict(release=release_id, reference_month=str(ref), commit=commit, quick=is_quick,
                previous_release=(prev or {}).get("release"),
                districts={d["key"]: dict(
                    name=d["name"], anchor_year=d["anchor_year"],
                    epc_last_month=d["summary"]["nowcast"]["epc_last_month"],
                    voa_last_year=d["summary"]["nowcast"]["voa_last_year"],
                    all_must_pass=d["summary"]["all_must_pass"],
                    months=d["monthly"][["month", "status", "household_central", "household_lo90",
                                         "household_hi90"]].to_dict("records"))
                    for d in Ds})
    json.dump(meta, open(os.path.join(out_dir, "release.json"), "w"), indent=2, default=float)
    return meta, new_rev


def load_previous(path):
    if not path or not os.path.exists(os.path.join(path, "release.json")):
        return None
    p = json.load(open(os.path.join(path, "release.json")))
    p["_dir"] = path
    return p


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--release", required=True, help="release id, YYYY-MM (the month it is issued)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--outputs", default=os.path.join(ROOT, "outputs"))
    ap.add_argument("--previous", default=None, help="folder of the previous release")
    a = ap.parse_args()
    meta, rev = build(a.release, a.outputs, load_previous(a.previous), a.out)
    print(f"release {a.release}: reference {meta['reference_month']}, "
          f"{len(meta['districts'])} districts, {len(rev)} new revisions -> {a.out}")
