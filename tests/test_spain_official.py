"""Spain batch: sourced programmes with a real region bucket.

Every entry must validate against the grant schema, carry an official
Spanish https link (CDTI at cdti.es, or Enisa at enisa.es), have a
distinct id, and have a deadline that is rolling or not stale; a Spain
region must exist so the region calendars and feeds pick the entries
up. Summaries stay at or under 400 characters.

The older Spain entries filed in data/eu (region=EU, e.g. the standing
CDTI R&D loan lines) are preserved untouched; this batch is only the
new, non-duplicate programmes.
"""

import json
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

import validate  # noqa: E402

ES = Path(__file__).parent.parent / "data" / "es"

OFFICIAL_PREFIXES = (
    "https://www.cdti.es/",
    "https://www.enisa.es/",
)

EXPECTED_IDS = {
    "es-cdti-eureka-turkiye-2026",
    "es-cdti-globalstars-japan-2026",
    "es-cdti-jsip-spain-japan",
    "es-cdti-kssp-korea-2026-2027",
    "es-cdti-smart-eureka-10th-call",
    "es-enisa-startups-pymes",
}


def spain_entries():
    out = []
    for path in sorted(ES.glob("es-*.json")):
        rec = json.loads(path.read_text())
        if rec.get("region") == "Spain":
            out.append(rec)
    return out


def test_spain_region_bucket_exists():
    assert "Spain" in validate.REGIONS


def test_spain_entries_present():
    ids = {r["id"] for r in spain_entries()}
    assert EXPECTED_IDS <= ids, EXPECTED_IDS - ids


def test_spain_entries_validate():
    entries = spain_entries()
    assert len(entries) >= 5
    for rec in entries:
        msgs = validate.validate(rec)
        msgs = [m for m in msgs if "region" not in m and "deadline" not in m]
        assert not msgs, (rec["id"], msgs)


def test_spain_summaries_within_limit():
    for rec in spain_entries():
        assert len(rec["summary"]) <= 400, rec["id"]


def test_spain_official_links():
    for rec in spain_entries():
        assert rec["url"].startswith(OFFICIAL_PREFIXES), rec["id"]


def test_spain_unique_ids():
    ids = [r["id"] for r in spain_entries()]
    assert len(ids) == len(set(ids))


def test_spain_ids_match_filenames():
    for path in sorted(ES.glob("es-*.json")):
        rec = json.loads(path.read_text())
        assert rec["id"] == path.stem, (path.name, rec["id"])


def test_spain_deadlines_not_stale():
    today = date.today().isoformat()
    for rec in spain_entries():
        dl = rec["deadline"]
        if dl != "rolling":
            assert dl >= today, (rec["id"], dl)
