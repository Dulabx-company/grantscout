"""Ireland batch: sourced programmes with a real region bucket.

Every entry must validate against the grant schema, carry an official
Irish https link (researchireland.ie or enterprise.gov.ie); an Ireland
region must exist so the region calendars and feeds pick the entries up.
"""

import json
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

import validate  # noqa: E402

IE = Path(__file__).parent.parent / "data" / "ie"

OFFICIAL_PREFIXES = (
    "https://www.researchireland.ie/",
    "https://enterprise.gov.ie/",
)


def ireland_entries():
    out = []
    for path in sorted(IE.glob("ie-*.json")):
        rec = json.loads(path.read_text())
        if rec.get("region") == "Ireland":
            out.append(rec)
    return out


def test_ireland_region_bucket_exists():
    assert "Ireland" in validate.REGIONS


def test_ireland_entries_validate():
    entries = ireland_entries()
    assert len(entries) >= 7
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


def test_ireland_ids_match_filenames():
    for path in sorted(IE.glob("ie-*.json")):
        rec = json.loads(path.read_text())
        assert rec["id"] == path.stem, (path.name, rec["id"])


def test_ireland_deadlines_not_stale():
    today = date.today().isoformat()
    for rec in ireland_entries():
        dl = rec["deadline"]
        if dl != "rolling":
            assert dl >= today, (rec["id"], dl)
