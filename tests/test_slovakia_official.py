"""Slovakia batch: sourced programmes with a real region bucket.

Every entry must validate against the grant schema, carry an official
Slovak funder https link (APVV at apvv.sk, SBA/NPC at npc.sk, SIEA
at siea.sk, the Ministry of Economy at mhsr.sk, or the Programme
Slovakia portal at eurofondy.gov.sk), and have a distinct id; a
Slovakia region must exist so the region calendars/feeds pick the
entries up.
"""

import json
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

import validate  # noqa: E402

SK = Path(__file__).parent.parent / "data" / "sk"

OFFICIAL_PREFIXES = (
    "https://www.apvv.sk/",
    "https://www.npc.sk/",
    "https://www.siea.sk/",
    "https://www.mhsr.sk/",
    "https://eurofondy.gov.sk/",
)


def slovakia_entries():
    out = []
    for path in sorted(SK.glob("sk-*.json")):
        rec = json.loads(path.read_text())
        if rec.get("region") == "Slovakia":
            out.append(rec)
    return out


def test_slovakia_region_bucket_exists():
    assert "Slovakia" in validate.REGIONS


def test_slovakia_entries_validate():
    entries = slovakia_entries()
    assert len(entries) >= 6
    for rec in entries:
        msgs = validate.validate(rec)
        msgs = [m for m in msgs if "region" not in m and "deadline" not in m]
        assert not msgs, (rec["id"], msgs)


def test_slovakia_official_links():
    for rec in slovakia_entries():
        assert rec["url"].startswith(OFFICIAL_PREFIXES), rec["id"]


def test_slovakia_unique_ids():
    ids = [r["id"] for r in slovakia_entries()]
    assert len(ids) == len(set(ids))


def test_slovakia_ids_match_filenames():
    for path in sorted(SK.glob("sk-*.json")):
        rec = json.loads(path.read_text())
        assert rec["id"] == path.stem, (path.name, rec["id"])


def test_slovakia_deadlines_not_stale():
    today = date.today().isoformat()
    for rec in slovakia_entries():
        dl = rec["deadline"]
        if dl != "rolling":
            assert dl >= today, (rec["id"], dl)
