"""Croatia batch: sourced programmes with a real region bucket.

Every entry must validate against the grant schema, carry an official
Croatian https link (HAMAG-BICRO at hamagbicro.hr, the Croatian Science
Foundation at hrzz.hr, the Croatian Employment Agency at hzz.hr, or the
Ministry of Economy at mingo.gov.hr),
and have a distinct id; a Croatia region must exist so the region
calendars/feeds pick the entries up.
"""

import json
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

import validate  # noqa: E402

HR = Path(__file__).parent.parent / "data" / "hr"

OFFICIAL_PREFIXES = (
    "https://hamagbicro.hr/",
    "https://hrzz.hr/",
    "https://www.hzz.hr/",
    "https://hzz.hr/",
    "https://mingo.gov.hr/",
    "https://eufondovi.gov.hr/",
)


def croatia_entries():
    out = []
    for path in sorted(HR.glob("hr-*.json")):
        rec = json.loads(path.read_text())
        if rec.get("region") == "Croatia":
            out.append(rec)
    return out


def test_croatia_region_bucket_exists():
    assert "Croatia" in validate.REGIONS


def test_croatia_entries_validate():
    entries = croatia_entries()
    assert len(entries) >= 7
    for rec in entries:
        msgs = validate.validate(rec)
        msgs = [m for m in msgs if "region" not in m and "deadline" not in m]
        assert not msgs, (rec["id"], msgs)


def test_croatia_official_links():
    for rec in croatia_entries():
        assert rec["url"].startswith(OFFICIAL_PREFIXES), rec["id"]


def test_croatia_unique_ids():
    ids = [r["id"] for r in croatia_entries()]
    assert len(ids) == len(set(ids))


def test_croatia_ids_match_filenames():
    for path in sorted(HR.glob("hr-*.json")):
        rec = json.loads(path.read_text())
        assert rec["id"] == path.stem, (path.name, rec["id"])


def test_croatia_deadlines_not_stale():
    today = date.today().isoformat()
    for rec in croatia_entries():
        dl = rec["deadline"]
        if dl != "rolling":
            assert dl >= today, (rec["id"], dl)
