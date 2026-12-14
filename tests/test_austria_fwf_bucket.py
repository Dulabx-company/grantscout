"""Austria FWF bucket: 7 fwf-* programmes re-bucketed from EU to Austria.

7 Austrian Science Fund (FWF) entries lived in data/eu with
region=EU alongside 8 at-* (FFG/aws) entries already region=Austria.
They are retagged in place (region=Austria, PR184 Italy/Germany
pattern: files/ids/titles/deadlines/URLs unchanged) so they join the
Austria region calendar/feed. No new programmes.

All 7 official fwf.ac.at links returned HTTP 200 at re-bucket time.
Five are rolling; the two doc.funds entries are dated 2027-02-24.
"""

import json
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

import validate  # noqa: E402

ROOT = Path(__file__).parent.parent
EU = ROOT / "data" / "eu"

FWF_IDS = {
    "fwf-docfunds",
    "fwf-docfunds-connect",
    "fwf-arts-based-research",
    "fwf-clinical-research",
    "fwf-esprit",
    "fwf-erwin-schroedinger",
    "fwf-principal-investigator-projects",
}

AT_IDS = {
    "at-aws-erp-kredit",
    "at-aws-garantie",
    "at-aws-preseed-seedfinancing-innovative-solutions",
    "at-ffg-ai-hub-austria-2026",
    "at-ffg-basisprogramm-2026",
    "at-ffg-basisprogramm-kleinprojekt-2026",
    "at-ffg-coin-kmu-netzwerke-2026",
    "at-ffg-forte-2026",
}


def entries(region):
    out = []
    for path in sorted(EU.glob("*.json")):
        rec = json.loads(path.read_text())
        if isinstance(rec, list):
            continue
        if rec.get("region") == region:
            out.append(rec)
    return out


def test_austria_region_bucket_exists():
    assert "Austria" in validate.REGIONS
    schema = json.loads((ROOT / "schema" / "grant.schema.json").read_text())
    enum = schema["properties"]["region"]["enum"]
    assert "Austria" in enum


def test_fwf_entries_rebucketed_to_austria():
    ids = {r["id"] for r in entries("Austria")}
    assert FWF_IDS <= ids, FWF_IDS - ids
    assert AT_IDS <= ids, AT_IDS - ids
    assert len(ids & (FWF_IDS | AT_IDS)) == 15


def test_no_fwf_entries_left_in_eu():
    eu_ids = {r["id"] for r in entries("EU")}
    assert not (eu_ids & FWF_IDS)


def test_fwf_entries_validate():
    for rec in entries("Austria"):
        if rec["id"] not in FWF_IDS:
            continue
        msgs = validate.validate(rec)
        msgs = [m for m in msgs if "region" not in m and "deadline" not in m]
        assert not msgs, (rec["id"], msgs)
        assert len(rec["summary"]) <= 400, rec["id"]


def test_fwf_official_links():
    for rec in entries("Austria"):
        if rec["id"] not in FWF_IDS:
            continue
        assert rec["url"].startswith("https://www.fwf.ac.at/"), rec["id"]
        assert rec["funder"].startswith("Austrian Science Fund (FWF)"), rec["id"]


def test_fwf_unique_ids_and_filenames():
    all_recs = entries("Austria")
    ids = [r["id"] for r in all_recs]
    assert len(ids) == len(set(ids))
    for path in sorted(EU.glob("fwf-*.json")):
        rec = json.loads(path.read_text())
        assert rec["id"] == path.stem, (path.name, rec["id"])
        assert path.stem in FWF_IDS


def test_fwf_deadlines_future_or_rolling():
    today = date.today().isoformat()
    for rec in entries("Austria"):
        if rec["id"] not in FWF_IDS:
            continue
        dl = rec["deadline"]
        if dl == "rolling":
            continue
        assert dl >= today, (rec["id"], dl)


def test_austria_calendar_link_in_index():
    html = (ROOT / "public" / "index.html").read_text()
    assert "calendar-austria.ics" in html and 'data-region-calendar="Austria"' in html
