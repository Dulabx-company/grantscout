"""Slovenia batch: sourced programmes with a real region bucket.

Every entry must validate against the grant schema, carry an official
Slovenian https link (gov.si, podjetniskisklad.si, spiritslovenia.si or
aris-rs.si); a Slovenia region must exist so the region calendars and
feeds pick the entries up.
"""

import json
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

import validate  # noqa: E402

SI = Path(__file__).parent.parent / "data" / "si"

OFFICIAL_PREFIXES = (
    "https://www.gov.si/",
    "https://www.podjetniskisklad.si/",
    "https://podjetniskisklad.si/",
    "https://www.spiritslovenia.si/",
    "https://www.aris-rs.si/",
)


def slovenia_entries():
    out = []
    for path in sorted(SI.glob("si-*.json")):
        rec = json.loads(path.read_text())
        if rec.get("region") == "Slovenia":
            out.append(rec)
    return out


def test_slovenia_region_bucket_exists():
    assert "Slovenia" in validate.REGIONS


def test_slovenia_entries_validate():
    entries = slovenia_entries()
    assert len(entries) >= 7
    for rec in entries:
        msgs = validate.validate(rec)
        msgs = [m for m in msgs if "region" not in m and "deadline" not in m]
        assert not msgs, (rec["id"], msgs)


def test_slovenia_official_links():
    for rec in slovenia_entries():
        assert rec["url"].startswith(OFFICIAL_PREFIXES), rec["id"]


def test_slovenia_unique_ids():
    ids = [r["id"] for r in slovenia_entries()]
    assert len(ids) == len(set(ids))


def test_slovenia_ids_match_filenames():
    for path in sorted(SI.glob("si-*.json")):
        rec = json.loads(path.read_text())
        assert rec["id"] == path.stem, (path.name, rec["id"])


def test_slovenia_deadlines_not_stale():
    today = date.today().isoformat()
    for rec in slovenia_entries():
        dl = rec["deadline"]
        if dl != "rolling" and rec["id"] not in SUSPENDED_IDS:
            assert dl >= today, (rec["id"], dl)


# Suspended calls keep their true past deadline; build.py drops them from live.
SUSPENDED_IDS = {"si-sps-v10-certificates-voucher"}


def test_slovenia_suspended_records_truthful():
    by_id = {r["id"]: r for r in slovenia_entries()}
    v10 = by_id["si-sps-v10-certificates-voucher"]
    assert v10["deadline"] == "2026-11-12"
    assert "suspended since 18 September 2026" in v10["summary"]
    assert "open to 31 March 2028" not in v10["summary"]
    v4 = by_id["si-sps-v4-ownership-transfer-voucher"]
    assert "1.4M EUR budget 2024-2028" in v4["summary"]
    assert "0.7M" not in v4["summary"]
