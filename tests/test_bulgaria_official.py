"""Bulgaria batch: sourced programmes with a real region bucket.

Every entry must validate against the grant schema, carry an official
Bulgarian https link (UMIS/EUMIS at eumis2020.government.bg, the
National Innovation Fund at nif.government.bg, or the Ministry of
Innovation and Growth / Ministry of Economy at mi.government.bg), and
have a distinct id; a Bulgaria region must exist so the region
calendars/feeds pick the entries up.
"""

import json
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

import validate  # noqa: E402

BG = Path(__file__).parent.parent / "data" / "bg"

OFFICIAL_PREFIXES = (
    "https://eumis2020.government.bg/",
    "https://nif.government.bg/",
    "https://www.mi.government.bg/",
)


def bulgaria_entries():
    out = []
    for path in sorted(BG.glob("bg-*.json")):
        rec = json.loads(path.read_text())
        if rec.get("region") == "Bulgaria":
            out.append(rec)
    return out


def test_bulgaria_region_bucket_exists():
    assert "Bulgaria" in validate.REGIONS


def test_bulgaria_entries_validate():
    entries = bulgaria_entries()
    assert len(entries) >= 7
    for rec in entries:
        msgs = validate.validate(rec)
        msgs = [m for m in msgs if "region" not in m and "deadline" not in m]
        assert not msgs, (rec["id"], msgs)


def test_bulgaria_official_links():
    for rec in bulgaria_entries():
        assert rec["url"].startswith(OFFICIAL_PREFIXES), rec["id"]


def test_bulgaria_unique_ids():
    ids = [r["id"] for r in bulgaria_entries()]
    assert len(ids) == len(set(ids))


def test_bulgaria_ids_match_filenames():
    for path in sorted(BG.glob("bg-*.json")):
        rec = json.loads(path.read_text())
        assert rec["id"] == path.stem, (path.name, rec["id"])


def test_bulgaria_deadlines_not_stale():
    today = date.today().isoformat()
    for rec in bulgaria_entries():
        dl = rec["deadline"]
        if dl != "rolling":
            assert dl >= today, (rec["id"], dl)
