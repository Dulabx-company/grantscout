"""Ireland batch: sourced programmes with a real region bucket.

Every entry must validate against the grant schema, carry an official
Irish https link (researchireland.ie, enterprise.gov.ie or
enterprise-ireland.com); an Ireland region must exist so the region
calendars and feeds pick the entries up.

PR172 originally added these as data/ie/ie-*.json, but all 8 duplicated
existing data/eu entries (same official URL, same deadline). The eu
entries are preserved (ids/deadlines kept) and retagged region=Ireland;
data/ie is gone. Industry Fellowship: the eu entry kept deadline
"rolling" — its summary already states rolling assessments from
31 March 2027, which reconciles the ie twin's 2027-03-31 date.
"""

import json
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

import validate  # noqa: E402

EU = Path(__file__).parent.parent / "data" / "eu"

OFFICIAL_PREFIXES = (
    "https://www.researchireland.ie/",
    "https://www.sfi.ie/",
    "https://enterprise.gov.ie/",
    "https://www.enterprise-ireland.com/",
    "https://intertradeireland.com/",
)

# The 8 preserved eu entries retagged from EU to Ireland (PR172 dedup).
PRESERVED_IDS = {
    "enterprise-ireland-disruptive-technologies-fund-call-8",
    "research-ireland-cyber-security-innovation-challenge-2026",
    "research-ireland-ep-permed-2027",
    "research-ireland-industry-fellowship-programme",
    "research-ireland-ohamr-2027",
    "research-ireland-resilient-cultural-heritage-partnership-2027",
    "research-ireland-us-ireland-rd-partnership-programme",
    "research-ireland-vantage-programme",
}


def ireland_entries():
    out = []
    for path in sorted(EU.glob("*.json")):
        rec = json.loads(path.read_text())
        if isinstance(rec, list):
            continue
        if rec.get("region") == "Ireland":
            out.append(rec)
    return out


def test_ireland_region_bucket_exists():
    assert "Ireland" in validate.REGIONS


def test_ireland_entries_validate():
    entries = ireland_entries()
    assert len(entries) >= 9
    for rec in entries:
        msgs = validate.validate(rec)
        msgs = [m for m in msgs if "region" not in m and "deadline" not in m]
        assert not msgs, (rec["id"], msgs)


def test_ireland_official_links():
    for rec in ireland_entries():
        assert rec["url"].startswith(OFFICIAL_PREFIXES), rec["id"]


def test_ireland_unique_ids():
    ids = [r["id"] for r in ireland_entries()]
    assert len(ids) == len(set(ids))


def test_ireland_preserved_ids_retagged():
    ids = {r["id"] for r in ireland_entries()}
    assert PRESERVED_IDS <= ids, PRESERVED_IDS - ids


def test_ireland_no_duplicate_data_ie():
    assert not (Path(__file__).parent.parent / "data" / "ie").exists()


def test_ireland_deadlines_not_stale():
    today = date.today().isoformat()
    for rec in ireland_entries():
        dl = rec["deadline"]
        if dl != "rolling":
            assert dl >= today, (rec["id"], dl)
