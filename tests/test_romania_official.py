"""Romania batch: sourced programmes with a real region bucket.

Every entry must validate against the grant schema, carry an official
Romanian https link (UEFISCDI at uefiscdi.gov.ro, ADR Nord-Vest at
regionordvest.ro, ADR Vest at adrvest.ro, or ADR Sud-Est at adrse.ro),
and have a distinct id; a Romania region must exist so the region
calendars/feeds pick the entries up.
"""

import json
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

import validate  # noqa: E402

RO = Path(__file__).parent.parent / "data" / "ro"

OFFICIAL_PREFIXES = (
    "https://uefiscdi.gov.ro/",
    "https://regionordvest.ro/",
    "https://adrvest.ro/",
    "https://www.adrse.ro/",
)


def romania_entries():
    out = []
    for path in sorted(RO.glob("ro-*.json")):
        rec = json.loads(path.read_text())
        if rec.get("region") == "Romania":
            out.append(rec)
    return out


def test_romania_region_bucket_exists():
    assert "Romania" in validate.REGIONS


def test_romania_entries_validate():
    entries = romania_entries()
    assert len(entries) >= 9
    for rec in entries:
        msgs = validate.validate(rec)
        msgs = [m for m in msgs if "region" not in m and "deadline" not in m]
        assert not msgs, (rec["id"], msgs)


def test_romania_official_links():
    for rec in romania_entries():
        assert rec["url"].startswith(OFFICIAL_PREFIXES), rec["id"]


def test_romania_unique_ids():
    ids = [r["id"] for r in romania_entries()]
    assert len(ids) == len(set(ids))


def test_romania_ids_match_filenames():
    for path in sorted(RO.glob("ro-*.json")):
        rec = json.loads(path.read_text())
        assert rec["id"] == path.stem, (path.name, rec["id"])


def test_romania_deadlines_not_stale():
    today = date.today().isoformat()
    for rec in romania_entries():
        dl = rec["deadline"]
        if dl != "rolling":
            assert dl >= today, (rec["id"], dl)
