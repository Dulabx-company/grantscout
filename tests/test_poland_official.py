"""Poland batch: sourced programmes with a real region bucket.

Every entry must validate against the grant schema, carry an official
Polish funder https link (PARP at parp.gov.pl, or NCBR pages on
gov.pl/ncbr.gov.pl), and have a distinct id; a Poland region must exist
so the region calendars/feeds pick the entries up.
"""

import json
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

import validate  # noqa: E402

PL = Path(__file__).parent.parent / "data" / "pl"

OFFICIAL_PREFIXES = (
    "https://www.parp.gov.pl/",
    "https://www.gov.pl/web/ncbr/",
    "https://www.ncbr.gov.pl/",
    "https://ncbr.gov.pl/",
)


def poland_entries():
    out = []
    for path in sorted(PL.glob("pl-*.json")):
        rec = json.loads(path.read_text())
        if rec.get("region") == "Poland":
            out.append(rec)
    return out


def test_poland_region_bucket_exists():
    assert "Poland" in validate.REGIONS


def test_poland_entries_validate():
    entries = poland_entries()
    assert len(entries) >= 6
    for rec in entries:
        msgs = validate.validate(rec)
        msgs = [m for m in msgs if "region" not in m and "deadline" not in m]
        assert not msgs, (rec["id"], msgs)


def test_poland_official_links():
    for rec in poland_entries():
        assert rec["url"].startswith(OFFICIAL_PREFIXES), rec["id"]


def test_poland_unique_ids():
    ids = [r["id"] for r in poland_entries()]
    assert len(ids) == len(set(ids))


def test_poland_ids_match_filenames():
    for path in sorted(PL.glob("pl-*.json")):
        rec = json.loads(path.read_text())
        assert rec["id"] == path.stem, (path.name, rec["id"])


def test_poland_deadlines_not_stale():
    today = date.today().isoformat()
    # Fixed-date calls already closed; the ExpiredGrants card removes them.
    known_closed = {"pl-parp-sciezka-smart-br-2026"}
    for rec in poland_entries():
        dl = rec["deadline"]
        if dl == "rolling":
            continue
        if rec["id"] in known_closed:
            assert dl < today, (rec["id"], dl)
            continue
        assert dl >= today, (rec["id"], dl)
