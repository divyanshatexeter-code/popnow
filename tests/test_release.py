"""Checks on the shadow release builder, using the outputs committed to the repository."""
import json
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import make_release as mr  # noqa: E402

OUTPUTS = os.path.join(ROOT, "outputs")
needs_outputs = pytest.mark.skipif(
    not os.path.exists(os.path.join(OUTPUTS, "v1", "summary.json")), reason="no v1 outputs")

SECTIONS = ["## 1. Reference month and data vintage", "## 2. What is counted", "## 3. Estimates",
            "## 4. What the ranges do not include", "## 5. Revisions log",
            "## 6. What this means for water planning"]


def test_rounding():
    assert mr.r(134706.2, 100) == 134700
    assert mr.r(2074.9, 10) == 2070
    assert mr.fmt(277599.9) == "277,600"


@needs_outputs
def test_first_release_has_every_section(tmp_path):
    meta, rev = mr.build("2027-01", OUTPUTS, None, str(tmp_path))
    text = (tmp_path / "release.md").read_text()
    for s in SECTIONS:
        assert s in text
    assert "provisional" in text
    assert rev == []
    for f in ["release.json", "district_monthly.csv", "zones.csv", "lsoa.csv", "revisions_log.csv"]:
        assert (tmp_path / f).exists()
    # The last 5 months are provisional (specification section 4)
    for d in meta["districts"].values():
        assert [m["status"] for m in d["months"][-5:]] == ["provisional"] * 5


@needs_outputs
def test_revision_over_half_percent_is_logged(tmp_path):
    first = tmp_path / "first"
    mr.build("2027-01", OUTPUTS, None, str(first))
    prev = json.loads((first / "release.json").read_text())
    key = next(iter(prev["districts"]))
    for m in prev["districts"][key]["months"]:
        m["household_central"] *= 0.99  # pretend the last release was 1% lower
    (first / "release.json").write_text(json.dumps(prev))
    second = tmp_path / "second"
    _, rev = mr.build("2027-02", OUTPUTS, mr.load_previous(str(first)), str(second))
    assert rev and all(abs(x["change_pct"]) > mr.REVISION_FLAG_PCT for x in rev)
    assert {x["district"] for x in rev} == {prev["districts"][key]["name"]}
    assert "| District | Month |" in (second / "release.md").read_text()


@needs_outputs
def test_small_changes_are_not_logged(tmp_path):
    first = tmp_path / "first"
    mr.build("2027-01", OUTPUTS, None, str(first))
    _, rev = mr.build("2027-02", OUTPUTS, mr.load_previous(str(first)), str(tmp_path / "second"))
    assert rev == []
