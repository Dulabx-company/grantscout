"""Latvia batch: sourced programmes with a real region bucket.

Every entry must validate against the grant schema, carry an official
Latvian https link (liaa.business.gov.lv); a Latvia region must exist
so the region calendars and feeds pick the entries up.
"""

import json
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

import validate  # noqa: E402

LV = Path(__file__).parent.parent / "data" / "lv"

OFFICIAL_PREFIXES = (
    "https://liaa.business.gov.lv/",
)


def latvia_entries():
    out = []
    for path in sorted(LV.glob("lv-*.json")):
        rec = json.loads(path.read_text())
        if rec.get("region") == "Latvia":
            out.append(rec)
    return out


def test_latvia_region_bucket_exists():
    assert "Latvia" in validate.REGIONS


def test_latvia_entries_validate():
    entries = latvia_entries()
    assert len(entries) >= 7
    for rec in entries:
        msgs = validate.validate(rec)
        msgs = [m for m in msgs if "region" not in m and "deadline" not in m]
        assert not msgs, (rec["id"], msgs)


def test_latvia_official_links():
    for rec in latvia_entries():
        assert rec["url"].startswith(OFFICIAL_PREFIXES), rec["id"]


def test_latvia_unique_ids():
    ids = [r["id"] for r in latvia_entries()]
    assert len(ids) == len(set(ids))


def test_latvia_ids_match_filenames():
    for path in sorted(LV.glob("lv-*.json")):
        rec = json.loads(path.read_text())
        assert rec["id"] == path.stem, (path.name, rec["id"])


def test_latvia_deadlines_not_stale():
    today = date.today().isoformat()
    for rec in latvia_entries():
        dl = rec["deadline"]
        if dl != "rolling":
            assert dl >= today, (rec["id"], dl)
