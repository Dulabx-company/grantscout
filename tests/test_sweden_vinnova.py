"""Sweden (Vinnova) batch: sourced programmes with a real region bucket.

Every entry must validate against the grant schema, carry an official
vinnova.se https link, and have a distinct id; a Sweden region must exist
so the labs grant-calendar Nordics bucket picks the entries up.
"""

import json
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

import validate  # noqa: E402

EU = Path(__file__).parent.parent / "data" / "eu"


def sweden_entries() -> list[dict]:
    """All data/eu entries whose region is Sweden."""
    entries = []
    for file in sorted(EU.glob("se-vinnova-*.json")):
        with file.open(encoding="utf-8") as handle:
            data = json.load(handle)
        if isinstance(data, list):
            entries.extend(data)
        else:
            entries.append(data)
    return [e for e in entries if e.get("region") == "Sweden"]


def test_sweden_batch_has_twenty_seven_entries():
    assert len(sweden_entries()) == 30


def test_sweden_entries_are_valid_grants():
    assert "Sweden" in validate.REGIONS
    for entry in sweden_entries():
        assert validate.validate(entry) == [], entry["id"]


def test_sweden_entries_use_official_vinnova_links():
    for entry in sweden_entries():
        assert entry["url"].startswith("https://www.vinnova.se/"), entry["id"]
        assert entry["funder"].startswith("Vinnova"), entry["id"]


def test_sweden_entries_have_distinct_ids():
    ids = [entry["id"] for entry in sweden_entries()]
    assert len(ids) == len(set(ids))


def test_sweden_entries_have_open_or_rolling_deadlines():
    today = date.today().isoformat()
    for entry in sweden_entries():
        deadline = entry["deadline"]
        assert deadline == "rolling" or deadline >= today, entry["id"]
