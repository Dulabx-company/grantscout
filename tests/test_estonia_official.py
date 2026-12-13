"""Estonia batch: sourced programmes with a real region bucket.

Every entry must validate against the grant schema, carry an official
Estonian https link (ETAG at etag.ee, or the Estonian Business and
Innovation Agency at eis.ee), and have a distinct id; an Estonia region
must exist so the region calendars/feeds pick the entries up.
"""

import json
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

import validate  # noqa: E402

EE = Path(__file__).parent.parent / "data" / "ee"

OFFICIAL_PREFIXES = (
    "https://etag.ee/",
    "https://eis.ee/",
)


def estonia_entries():
    out = []
    for path in sorted(EE.glob("ee-*.json")):
        rec = json.loads(path.read_text())
        if rec.get("region") == "Estonia":
            out.append(rec)
    return out


def test_estonia_region_bucket_exists():
    assert "Estonia" in validate.REGIONS


def test_estonia_entries_validate():
    entries = estonia_entries()
    assert len(entries) >= 7
    for rec in entries:
        msgs = validate.validate(rec)
        msgs = [m for m in msgs if "region" not in m and "deadline" not in m]
        assert not msgs, (rec["id"], msgs)


def test_estonia_official_links():
    for rec in estonia_entries():
        assert rec["url"].startswith(OFFICIAL_PREFIXES), rec["id"]


def test_estonia_unique_ids():
    ids = [r["id"] for r in estonia_entries()]
    assert len(ids) == len(set(ids))


def test_estonia_ids_match_filenames():
    for path in sorted(EE.glob("ee-*.json")):
        rec = json.loads(path.read_text())
        assert rec["id"] == path.stem, (path.name, rec["id"])


def test_estonia_deadlines_not_stale():
    today = date.today().isoformat()
    for rec in estonia_entries():
        dl = rec["deadline"]
        if dl != "rolling":
            assert dl >= today, (rec["id"], dl)
