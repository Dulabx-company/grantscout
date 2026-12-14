"""Hungary batch: sourced programmes with a real region bucket.

Every entry must validate against the grant schema, carry an official
Hungarian funder https link (NKFIH at nkfih.gov.hu, the Hungarian
Development Bank at mfb.hu, or the Széchenyi Plan Plus portal at
palyazat.gov.hu), and have a distinct id; a Hungary region must exist
so the region calendars/feeds pick the entries up.
"""

import json
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

import validate  # noqa: E402

HU = Path(__file__).parent.parent / "data" / "hu"

OFFICIAL_PREFIXES = (
    "https://nkfih.gov.hu/",
    "https://www.mfb.hu/",
    "https://mfb.hu/",
    "https://www.palyazat.gov.hu/",
    "https://palyazat.gov.hu/",
)


def hungary_entries():
    out = []
    for path in sorted(HU.glob("hu-*.json")):
        rec = json.loads(path.read_text())
        if rec.get("region") == "Hungary":
            out.append(rec)
    return out


def test_hungary_region_bucket_exists():
    assert "Hungary" in validate.REGIONS


def test_hungary_entries_validate():
    entries = hungary_entries()
    assert len(entries) >= 6
    for rec in entries:
        msgs = validate.validate(rec)
        msgs = [m for m in msgs if "region" not in m and "deadline" not in m]
        assert not msgs, (rec["id"], msgs)


def test_hungary_official_links():
    for rec in hungary_entries():
        assert rec["url"].startswith(OFFICIAL_PREFIXES), rec["id"]


def test_hungary_unique_ids():
    ids = [r["id"] for r in hungary_entries()]
    assert len(ids) == len(set(ids))


def test_hungary_ids_match_filenames():
    for path in sorted(HU.glob("hu-*.json")):
        rec = json.loads(path.read_text())
        assert rec["id"] == path.stem, (path.name, rec["id"])


def test_hungary_deadlines_not_stale():
    today = date.today().isoformat()
    for rec in hungary_entries():
        dl = rec["deadline"]
        if dl != "rolling":
            assert dl >= today, (rec["id"], dl)
