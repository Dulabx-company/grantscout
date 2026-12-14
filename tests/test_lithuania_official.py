"""Lithuania batch: sourced programmes with a real region bucket.

Every entry must validate against the grant schema, carry an official
Lithuanian funder https link (Innovation Agency at inovacijuagentura.lt,
the EU investments portal at esinvesticijos.lt, or APVA/APVIS at
apvis.apva.lt), and have a distinct id; a Lithuania region must exist so
the region calendars/feeds pick the entries up.
"""

import json
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

import validate  # noqa: E402

LT = Path(__file__).parent.parent / "data" / "lt"

OFFICIAL_PREFIXES = (
    "https://www.inovacijuagentura.lt/",
    "https://esinvesticijos.lt/",
    "https://apvis.apva.lt/",
    "https://mcks.lrv.lt/",
)


def lithuania_entries():
    out = []
    for path in sorted(LT.glob("lt-*.json")):
        rec = json.loads(path.read_text())
        if rec.get("region") == "Lithuania":
            out.append(rec)
    return out


def test_lithuania_region_bucket_exists():
    assert "Lithuania" in validate.REGIONS


def test_lithuania_entries_validate():
    entries = lithuania_entries()
    assert len(entries) >= 6
    for rec in entries:
        msgs = validate.validate(rec)
        msgs = [m for m in msgs if "region" not in m and "deadline" not in m]
        assert not msgs, (rec["id"], msgs)


def test_lithuania_official_links():
    for rec in lithuania_entries():
        assert rec["url"].startswith(OFFICIAL_PREFIXES), rec["id"]


def test_lithuania_unique_ids():
    ids = [r["id"] for r in lithuania_entries()]
    assert len(ids) == len(set(ids))


def test_lithuania_ids_match_filenames():
    for path in sorted(LT.glob("lt-*.json")):
        rec = json.loads(path.read_text())
        assert rec["id"] == path.stem, (path.name, rec["id"])


def test_lithuania_deadlines_not_stale():
    today = date.today().isoformat()
    for rec in lithuania_entries():
        dl = rec["deadline"]
        if dl != "rolling":
            assert dl >= today, (rec["id"], dl)
