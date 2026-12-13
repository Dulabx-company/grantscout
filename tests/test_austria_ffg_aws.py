"""Austria batch: sourced programmes with a real region bucket.

Every entry must validate against the grant schema, carry an official
ffg.at or aws.at https link, and have a distinct id; an Austria region
must exist so the region calendars/feeds pick the entries up.
"""

import json
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

import validate  # noqa: E402

EU = Path(__file__).parent.parent / "data" / "eu"


def austria_entries() -> list[dict]:
    """All data/eu entries whose region is Austria."""
    entries = []
    for file in sorted(EU.glob("at-*.json")):
        with file.open(encoding="utf-8") as handle:
            data = json.load(handle)
        if isinstance(data, list):
            entries.extend(data)
        else:
            entries.append(data)
    return [e for e in entries if e.get("region") == "Austria"]


def test_austria_batch_has_eight_entries():
    assert len(austria_entries()) == 8


def test_austria_entries_are_valid_grants():
    assert "Austria" in validate.REGIONS
    for entry in austria_entries():
        assert validate.validate(entry) == [], entry["id"]


def test_austria_entries_use_official_ffg_or_aws_links():
    for entry in austria_entries():
        assert (
            entry["url"].startswith("https://www.ffg.at/")
            or entry["url"].startswith("https://www.aws.at/")
        ), entry["id"]


def test_austria_entries_have_distinct_ids():
    ids = [entry["id"] for entry in austria_entries()]
    assert len(ids) == len(set(ids))


def test_austria_entries_have_open_or_rolling_deadlines():
    today = date.today().isoformat()
    for entry in austria_entries():
        deadline = entry["deadline"]
        assert deadline == "rolling" or deadline >= today, entry["id"]
