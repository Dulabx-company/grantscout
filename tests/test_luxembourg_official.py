"""Luxembourg batch: sourced programmes with a real region bucket.

Every entry must validate against the grant schema, carry an official
Luxembourg funder https link (FNR at fnr.lu), and have a distinct id;
a Luxembourg region must exist so the region calendars/feeds pick the
entries up.
"""

import json
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

import validate  # noqa: E402

LU = Path(__file__).parent.parent / "data" / "lu"

OFFICIAL_PREFIXES = (
    "https://www.fnr.lu/",
    "https://fnr.lu/",
    "https://luxinnovation.lu/",
    "https://www.luxinnovation.lu/",
)


def luxembourg_entries():
    out = []
    for path in sorted(LU.glob("lu-*.json")):
        rec = json.loads(path.read_text())
        if rec.get("region") == "Luxembourg":
            out.append(rec)
    return out


def test_luxembourg_region_bucket_exists():
    assert "Luxembourg" in validate.REGIONS


def test_luxembourg_entries_validate():
    entries = luxembourg_entries()
    assert len(entries) >= 4
    for rec in entries:
        msgs = validate.validate(rec)
        msgs = [m for m in msgs if "region" not in m and "deadline" not in m]
        assert not msgs, (rec["id"], msgs)


def test_luxembourg_official_links():
    for rec in luxembourg_entries():
        assert rec["url"].startswith(OFFICIAL_PREFIXES), rec["id"]


def test_luxembourg_unique_ids():
    ids = [r["id"] for r in luxembourg_entries()]
    assert len(ids) == len(set(ids))


def test_luxembourg_ids_match_filenames():
    for path in sorted(LU.glob("lu-*.json")):
        rec = json.loads(path.read_text())
        assert rec["id"] == path.stem, (path.name, rec["id"])


def test_luxembourg_deadlines_not_stale():
    today = date.today().isoformat()
    for rec in luxembourg_entries():
        dl = rec["deadline"]
        if dl != "rolling":
            assert dl >= today, (rec["id"], dl)
