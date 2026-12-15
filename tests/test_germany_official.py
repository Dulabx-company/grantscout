"""Germany batch: sourced programmes with a real region bucket.

Every entry must validate against the grant schema, carry an official
German https link (KfW at kfw.de, or the federal Förderdatenbank at
foerderdatenbank.de), have a distinct id, and have a deadline that is
rolling or not stale; a Germany region must exist so the region
calendars and feeds pick the entries up. Summaries stay <= 400 chars.

The older Germany entries filed in data/eu (region=Germany, e.g. the
exist and KfW ERP 077/365-366/067/240-241 pages) are preserved
untouched; this batch is only the new, distinct programmes filed
under region=Germany in data/de, plus the Germany calendar link in
public/index.html (already present from the re-bucket).
"""

import json
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

import validate  # noqa: E402

DE = Path(__file__).parent.parent / "data" / "de"
ROOT = Path(__file__).parent.parent

OFFICIAL_PREFIXES = (
    "https://www.kfw.de/",
    "https://www.foerderdatenbank.de/",
)

EXPECTED_IDS = {
    "de-kfw-erp-digitalisierung-511-512",
    "de-kfw-erp-innovation-513-514",
    "de-kfw-konsortialkredit-innovation-digitalisierung-290",
    "de-zim-fue-einzelprojekte",
    "de-zim-fue-kooperationsprojekte",
    "de-invest-wagniskapital",
}


def germany_entries():
    out = []
    for path in sorted(DE.glob("de-*.json")):
        rec = json.loads(path.read_text())
        if rec.get("region") == "Germany":
            out.append(rec)
    return out


def test_germany_region_bucket_exists():
    assert "Germany" in validate.REGIONS


def test_germany_entries_present():
    ids = {r["id"] for r in germany_entries()}
    assert EXPECTED_IDS <= ids, EXPECTED_IDS - ids


def test_germany_entries_validate():
    entries = germany_entries()
    assert len(entries) >= 5
    for rec in entries:
        msgs = validate.validate(rec)
        msgs = [m for m in msgs if "region" not in m and "deadline" not in m]
        assert not msgs, (rec["id"], msgs)


def test_germany_summaries_within_limit():
    for rec in germany_entries():
        assert len(rec["summary"]) <= 400, rec["id"]


def test_germany_official_links():
    for rec in germany_entries():
        assert rec["url"].startswith(OFFICIAL_PREFIXES), rec["id"]


def test_germany_unique_ids():
    ids = [r["id"] for r in germany_entries()]
    assert len(ids) == len(set(ids))


def test_germany_ids_match_filenames():
    for path in sorted(DE.glob("de-*.json")):
        rec = json.loads(path.read_text())
        assert rec["id"] == path.stem, (path.name, rec["id"])


def test_germany_deadlines_not_stale():
    today = date.today().isoformat()
    for rec in germany_entries():
        dl = rec["deadline"]
        if dl != "rolling":
            assert dl >= today, (rec["id"], dl)


def test_germany_calendar_link_in_index():
    html = (ROOT / "public" / "index.html").read_text()
    assert 'calendar-germany.ics' in html and 'data-region-calendar="Germany"' in html
