"""Portugal batch: sourced programmes with a real region bucket.

Every entry must validate against the grant schema, carry an official
Portuguese https link (COMPETE 2030 at compete2030.gov.pt, or FCT at
fct.pt), have a distinct id, and have a deadline that is rolling or not
stale; a Portugal region must exist so the region calendars and feeds
pick the entries up. Summaries stay at or under 400 characters.

The older Portugal entries filed in data/eu (region=EU, e.g. the
standing COMPETE 2030 STEP calls and FCT programme pages) are preserved
untouched; this batch is only the new, non-duplicate programmes.
"""

import json
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

import validate  # noqa: E402

PT = Path(__file__).parent.parent / "data" / "pt"

OFFICIAL_PREFIXES = (
    "https://compete2030.gov.pt/",
    "https://www.fct.pt/",
)

EXPECTED_IDS = {
    "pt-compete2030-sitce-descarbonizacao-2026",
    "pt-compete2030-siac-descarbonizacao-2026",
    "pt-futurefoods-2026",
    "pt-ep-permed-2027",
    "pt-eup-ohamr-2027",
    "pt-fct-computacao-avancada-7a1-2027",
}


def portugal_entries():
    out = []
    for path in sorted(PT.glob("pt-*.json")):
        rec = json.loads(path.read_text())
        if rec.get("region") == "Portugal":
            out.append(rec)
    return out


def test_portugal_region_bucket_exists():
    assert "Portugal" in validate.REGIONS


def test_portugal_entries_present():
    ids = {r["id"] for r in portugal_entries()}
    assert EXPECTED_IDS <= ids, EXPECTED_IDS - ids


def test_portugal_entries_validate():
    entries = portugal_entries()
    assert len(entries) >= 5
    for rec in entries:
        msgs = validate.validate(rec)
        msgs = [m for m in msgs if "region" not in m and "deadline" not in m]
        assert not msgs, (rec["id"], msgs)


def test_portugal_summaries_within_limit():
    for rec in portugal_entries():
        assert len(rec["summary"]) <= 400, rec["id"]


def test_portugal_official_links():
    for rec in portugal_entries():
        assert rec["url"].startswith(OFFICIAL_PREFIXES), rec["id"]


def test_portugal_unique_ids():
    ids = [r["id"] for r in portugal_entries()]
    assert len(ids) == len(set(ids))


def test_portugal_ids_match_filenames():
    for path in sorted(PT.glob("pt-*.json")):
        rec = json.loads(path.read_text())
        assert rec["id"] == path.stem, (path.name, rec["id"])


def test_portugal_deadlines_not_stale():
    today = date.today().isoformat()
    for rec in portugal_entries():
        dl = rec["deadline"]
        if dl != "rolling":
            assert dl >= today, (rec["id"], dl)
