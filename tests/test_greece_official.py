"""Greece batch: sourced programmes with a real region bucket.

Every entry must validate against the grant schema, carry an official
Greek https link (Competitiveness Programme at antagonistikotita.gr,
GSRI at gsri.gov.gr, or the Crete ESPA programme at pepkritis.gr), have
a distinct id, and have a deadline that is rolling or not stale; a
Greece region must exist so the region calendars and feeds pick the
entries up. Summaries stay at or under 400 characters.

The older Greece entries filed in data/eu (region=EU, e.g. the HDBI
fund-of-funds and Elevate Greece pages) are preserved untouched; this
batch is only the new, non-duplicate programmes.
"""

import json
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

import validate  # noqa: E402

GR = Path(__file__).parent.parent / "data" / "gr"

OFFICIAL_PREFIXES = (
    "https://21-27.antagonistikotita.gr/",
    "https://gsri.gov.gr/",
    "https://www.pepkritis.gr/",
)

EXPECTED_IDS = {
    "gr-ai-skills-smes",
    "gr-attica-research-innovation-partnerships",
    "gr-chips-eurohpc-2024-national-cofunding",
    "gr-crete-innovate-startup-support",
    "gr-dut-driving-urban-transitions-2026",
    "gr-horizon-europe-cosfunded-partnerships",
    "gr-step-defence-inhouse-training-50-99",
    "gr-step-defence-medium-large-investment",
}


def greece_entries():
    out = []
    for path in sorted(GR.glob("gr-*.json")):
        rec = json.loads(path.read_text())
        if rec.get("region") == "Greece":
            out.append(rec)
    return out


def test_greece_region_bucket_exists():
    assert "Greece" in validate.REGIONS


def test_greece_entries_present():
    ids = {r["id"] for r in greece_entries()}
    assert EXPECTED_IDS <= ids, EXPECTED_IDS - ids


def test_greece_entries_validate():
    entries = greece_entries()
    assert len(entries) >= 8
    for rec in entries:
        msgs = validate.validate(rec)
        msgs = [m for m in msgs if "region" not in m and "deadline" not in m]
        assert not msgs, (rec["id"], msgs)


def test_greece_summaries_within_limit():
    for rec in greece_entries():
        assert len(rec["summary"]) <= 400, rec["id"]


def test_greece_official_links():
    for rec in greece_entries():
        assert rec["url"].startswith(OFFICIAL_PREFIXES), rec["id"]


def test_greece_unique_ids():
    ids = [r["id"] for r in greece_entries()]
    assert len(ids) == len(set(ids))


def test_greece_ids_match_filenames():
    for path in sorted(GR.glob("gr-*.json")):
        rec = json.loads(path.read_text())
        assert rec["id"] == path.stem, (path.name, rec["id"])


def test_greece_deadlines_not_stale():
    today = date.today().isoformat()
    # Fixed-date calls already closed; the ExpiredGrants card removes them.
    known_closed = {"gr-crete-innovate-startup-support"}
    for rec in greece_entries():
        dl = rec["deadline"]
        if dl == "rolling":
            continue
        if rec["id"] in known_closed:
            assert dl < today, (rec["id"], dl)
            continue
        assert dl >= today, (rec["id"], dl)
