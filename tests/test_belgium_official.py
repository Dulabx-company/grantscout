"""Belgium batch: sourced programmes with a real region bucket.

Every entry must validate against the grant schema, carry an official
Belgian funder https link (VLAIO, Innoviris, SPW Wallonie, FNRS or
BELSPO), and have a distinct id; a Belgium region must exist so the
region calendars/feeds pick the entries up.
"""

import json
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

import validate  # noqa: E402

EU = Path(__file__).parent.parent / "data" / "eu"

OFFICIAL_PREFIXES = (
    "https://www.vlaio.be/",
    "https://www.innoviris.brussels/",
    "https://recherche.wallonie.be/",
    "https://www.fnrs.be/",
    "https://www.frs-fnrs.be/",
    "https://eo.belspo.be/",
    "https://www.belspo.be/",
)


def belgium_entries() -> list[dict]:
    """All data/eu be-* entries whose region is Belgium."""
    entries = []
    for file in sorted(EU.glob("be-*.json")):
        with file.open(encoding="utf-8") as handle:
            data = json.load(handle)
        if isinstance(data, list):
            entries.extend(data)
        else:
            entries.append(data)
    return [e for e in entries if e.get("region") == "Belgium"]


def test_belgium_batch_has_nineteen_entries():
    assert len(belgium_entries()) == 19


def test_belgium_entries_are_valid_grants():
    assert "Belgium" in validate.REGIONS
    for entry in belgium_entries():
        assert validate.validate(entry) == [], entry["id"]


def test_belgium_entries_use_official_links():
    for entry in belgium_entries():
        assert entry["url"].startswith(OFFICIAL_PREFIXES), entry["id"]


def test_belgium_entries_have_distinct_ids():
    ids = [entry["id"] for entry in belgium_entries()]
    assert len(ids) == len(set(ids))


def test_belgium_entries_have_open_or_rolling_deadlines():
    today = date.today().isoformat()
    for entry in belgium_entries():
        deadline = entry["deadline"]
        assert deadline == "rolling" or deadline >= today, entry["id"]


def test_belgium_entries_ids_match_filenames():
    for entry in belgium_entries():
        assert (EU / f"{entry['id']}.json").is_file(), entry["id"]
